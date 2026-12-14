// Text-only entry point for the installed ModelBridge. No agent or filesystem tools.
import {createRequire} from 'node:module';
import {homedir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const install = join(homedir(), '.local', 'share', 'modelbridge');
const local = createRequire(join(install, 'package.json'));
const load = name => import(pathToFileURL(join(install, 'src', name)).href);
process.chdir(install);
local('dotenv').config({path:join(install,'.env'), override:true, quiet:true});
if (process.env.DEEPSEEK_BASE_URL !== 'https://api.deepseek.com') {
  throw new Error('This integration requires the configured DeepSeek endpoint.');
}
if (!process.env.DEEPSEEK_API_KEY?.trim()) throw new Error('ModelBridge is not configured.');
process.env.BRIDGE_STATE_DIR = join(install, '.state');
process.env.DOTENV_CONFIG_QUIET = 'true';
process.env.DEEPSEEK_MAX_OUTPUT_TOKENS = '32768';
process.env.BRIDGE_SYNC_WINDOW_MS = '1';
console.log = () => {};
const {StdioServerTransport} = local('@modelcontextprotocol/sdk/server/stdio.js');
const {createMcpServer} = await load('mcp.ts');
const {createRegistry} = await load('agent/jobs.ts');
const {flashRunner, FLASH_HARD_WALL_MS} = await load('harness/flash.ts');
const flash = createRegistry(flashRunner, {
  harnessName:'flash', maxConcurrent:1, hardWallMs:FLASH_HARD_WALL_MS
});
const server = createMcpServer(undefined, undefined, flash);
let stopped = false;
async function close() {
  if (stopped) return;
  stopped = true;
  flash.shutdown();
  await server.close();
}
process.stdin.on('end', close);
process.on('SIGINT', close);
process.on('SIGTERM', close);
await server.connect(new StdioServerTransport());
