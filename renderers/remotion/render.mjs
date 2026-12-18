import fs from 'node:fs';
import path from 'node:path';
import {bundle} from '@remotion/bundler';
import {selectComposition,renderMedia} from '@remotion/renderer';
const [specPath,outputLocation]=process.argv.slice(2);
const inputProps=JSON.parse(fs.readFileSync(specPath,'utf8'));
const serveUrl=await bundle({entryPoint:path.resolve('index.jsx')});
const composition=await selectComposition({serveUrl,id:'Title',inputProps});
await renderMedia({composition,serveUrl,codec:'h264',outputLocation,inputProps});
