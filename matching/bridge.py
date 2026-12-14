"""Minimal stdio MCP client for the local ModelBridge text-only tool."""
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
import json
import os
import re
import subprocess
import time

from .payload import compact_json

LAUNCHER = Path(__file__).with_name('flash-stdio.mjs')
POLL_SECONDS = 25


class ApprovalRequired(RuntimeError):
    pass


def classify(text):
    """The installed MCP returns text wrappers for asynchronous jobs."""
    if text.startswith(('⏸', '等待审批')):
        raise ApprovalRequired(text)
    if text.startswith(('❌', '⛔')):
        raise RuntimeError(text)
    if text.startswith('⏳'):
        job = re.search(r'(?m)^job_id:\s*([-\w]+)\s*$', text)
        if not job:
            raise RuntimeError('ModelBridge 未返回任务号')
        return 'running', job[1]
    return 'done', None


def decode_reply(body):
    """Retry invalid JSON only for bare TeX control words in explanation strings."""
    try:
        return json.loads(body), 0
    except json.JSONDecodeError as exc:
        if not exc.msg.startswith('Invalid \\'):
            raise
    count = 0
    evidence = re.compile(r'("(?:reason|remaining)"\s*:\s*")((?:[^"\\]|\\.)*)"')
    command = re.compile(r'\\\\|\\(?!u[0-9a-fA-F]{4})([A-Za-z]{2,})')

    def repair(field):
        def escape(match):
            nonlocal count
            if not match[1]:
                return match[0]
            count += 1
            return '\\' + match[0]
        return field[1] + command.sub(escape, field[2]) + '"'

    return json.loads(evidence.sub(repair, body)), count


def unpack(text):
    state, _ = classify(text)
    if state != 'done':
        raise ValueError('任务仍在运行')
    body, nonce = text.strip(), None
    if body.startswith('✅'):
        code = re.search(r'验证码[:：]\s*([A-Za-z0-9-]+)', body.splitlines()[0])
        parts = re.split(r'(?m)^─{4,}\s*$', body)
        if not code or len(parts) != 3:
            raise ValueError('ModelBridge 完成消息缺失验证码或边界')
        nonce, body = code[1], parts[1].strip()
    usage = re.search(r'\n+\[deepseek: ([^\n]+)\]\s*$', body)
    if usage:
        body = body[:usage.start()].strip()
    fence = re.fullmatch(r'```(?:json)?\s*(.*?)\s*```', body, re.S | re.I)
    if fence:
        body = fence[1]
    reply, repairs = decode_reply(body)
    return dict(nonce=nonce, usage=usage[1] if usage else None, reply=reply, repairs=repairs)


def _receive(pipe, q):
    try:
        for line in pipe:
            q.put(json.loads(line))
    except (OSError, ValueError) as exc:
        q.put(exc)
    finally:
        q.put(None)


class Flash:
    def __init__(self, launcher=LAUNCHER):
        self.launcher = Path(launcher).resolve()
        self.seq = 0
        self.proc = None

    def start(self):
        if not self.launcher.is_file():
            raise FileNotFoundError(f'找不到 ModelBridge 启动器 {self.launcher}')
        # Use the existing installation. The launcher owns credential loading.
        env = dict(os.environ, BRIDGE_SYNC_WINDOW_MS='1')
        self.q = Queue()
        self.proc = subprocess.Popen(['node', str(self.launcher)], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     env=env, cwd=self.launcher.parent, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.reader = Thread(target=_receive, args=(self.proc.stdout, self.q), daemon=True)
        self.reader.start()
        self.rpc('initialize', {'protocolVersion':'2025-06-18','capabilities':{},
                                'clientInfo':{'name':'block-matching','version':'1.0'}})
        self.rpc('notifications/initialized', {}, notification=True)

    def close(self):
        if self.proc is None:
            return
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.reader.join(timeout=1)
        self.proc.stdout.close()
        self.proc = None

    def rpc(self, method, params, notification=False):
        self.seq += 1
        message = {'jsonrpc':'2.0', 'method':method, 'params':params}
        if not notification:
            message['id'] = self.seq
        encoded = compact_json(message).encode('utf-8')
        if len(encoded) >= 2_000_000:
            raise ValueError('请求超出 ModelBridge 2MB 上限')
        self.proc.stdin.write(encoded + b'\n')
        self.proc.stdin.flush()
        if notification:
            return None
        deadline = time.monotonic() + 75
        while True:
            try:
                packet = self.q.get(timeout=max(0, deadline - time.monotonic()))
            except Empty:
                raise TimeoutError('ModelBridge MCP 首次响应或轮询超时') from None
            if packet is None or isinstance(packet, Exception):
                raise RuntimeError('ModelBridge stdout 关闭或数据格式错误')
            if packet.get('id') == self.seq:
                if 'error' in packet:
                    raise RuntimeError(str(packet['error']))
                return packet['result']

    def call(self, request, log):
        if not self.proc:
            self.start()
        name, args = 'deepseek_flash', request
        while True:
            result = self.rpc('tools/call', {'name': name, 'arguments': args})
            text = '\n'.join(c['text'] for c in result['content'] if c['type']=='text')
            if result.get('isError'):
                raise RuntimeError(text)
            state, job_id = classify(text)
            log(dict(tool=name, status=state, job_id=job_id or args.get('job_id')))
            if state == 'done':
                return text
            name = 'deepseek_agent_poll'
            args = dict(job_id=job_id, wait_seconds=POLL_SECONDS)
