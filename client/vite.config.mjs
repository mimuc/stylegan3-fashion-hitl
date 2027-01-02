import { execSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Version of the client, e.g. "0.2.0+08552df": number from package.json (increase it with every change) and Git commit
const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url)));
let commit = 'unknown';
try {
  commit = execSync('git rev-parse --short=7 HEAD', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim();
} catch {
  console.warn('The Git commit could not be read, the client version will not include it.');
}

export default defineConfig({
  plugins: [react()],
  define: { __CLIENT_VERSION__: JSON.stringify(`${version}+${commit}`) },
  // For "npm start": the flask-server on this computer. Port 5001, because macOS uses 5000 itself.
  server: { port: 3000, proxy: { '/api': process.env.API_SERVER || 'http://127.0.0.1:5001' } },
  build: { outDir: 'build' },
});
