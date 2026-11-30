// Bundle src/main.js (+ three.js) into dist/bundle.js for the render page.
import * as esbuild from 'esbuild';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export async function build() {
  await esbuild.build({
    entryPoints: [path.join(ROOT, 'src/main.js')], bundle: true, format: 'iife',
    outfile: path.join(ROOT, 'dist/bundle.js'), sourcemap: 'inline', target: 'es2022', logLevel: 'warning',
  });
}
if (process.argv[1] === fileURLToPath(import.meta.url)) build().then(() => console.log('built dist/bundle.js'));
