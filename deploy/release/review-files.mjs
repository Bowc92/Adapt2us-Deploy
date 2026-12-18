import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { lstat, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { assess } from './release-gate.mjs';

const GATES = new Set(['mapping','build','behavior','security','license','identity','cost','staging','rollback','approval']);
async function regular(path,max) {
  const s=await lstat(path);
  if (!s.isFile() || s.isSymbolicLink() || s.size>max) throw Error('invalid_file');
  return s.size;
}
async function sha(path,max) {
  const expected=await regular(path,max), h=createHash('sha256');
  let bytes=0;
  for await (const chunk of createReadStream(path)) {
    bytes+=chunk.length;if(bytes>max)throw Error('oversize');h.update(chunk);
  }
  if(bytes!==expected)throw Error('size_changed');
  return h.digest('hex');
}
async function load(path,max) {
  await regular(path,max);
  const data=await readFile(path);
  if(data.length>max)throw Error('oversize');
  return JSON.parse(data.toString('utf8'));
}

// Input and trust policy must be held in a trusted, read-only review directory.
// This is an offline review tool, not a sandbox or production executor.
export async function reviewFiles(root,policyPath,phase,now) {
  const blocked=reason=>({status:'blocked',blockers:[reason],executed:false,releaseAuthorized:false});
  try {
    const directory=await lstat(root);
    if (!directory.isDirectory() || directory.isSymbolicLink()) return blocked('invalid_review_directory');
    const subject=await load(join(root,'subject.json'),8192);
    const attestations=await load(join(root,'attestations.json'),131072);
    const policy=await load(policyPath,131072);
    const result=assess(subject,attestations,policy,phase,now);
    if(result.status==='blocked')return result;
    if(await sha(join(root,'artifact.bin'),256*1024*1024)!==subject.artifact)return blocked('artifact_digest_mismatch');
    const evidence=await lstat(join(root,'evidence'));
    if (!evidence.isDirectory() || evidence.isSymbolicLink()) return blocked('invalid_evidence_directory');
    for(const a of attestations){
      if(!GATES.has(a.gate))return blocked('invalid_gate');
      if(await sha(join(root,'evidence',a.gate+'.json'),16*1024*1024)!==a.evidence)return blocked('evidence_digest_mismatch_'+a.gate);
    }
    // A portable observation for local supervision. Keep hosts, paths, keys, and raw evidence private.
    const receipt = {
      format:'adapt2us.artifact-observation.v1', phase, subject:result.subject,
      commit:subject.commit, artifact:subject.artifact, releaseAuthorized:false, executed:false
    };
    return {...result,artifactBytesVerified:true,evidenceBytesVerified:true,receipt};
  }catch{return blocked('review_files_missing_or_invalid');}
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  const [root,policy,phase,...extra]=process.argv.slice(2);
  if(!root||!policy||!phase||extra.length){console.error('Usage: node review-files.mjs REVIEW_DIRECTORY TRUST_POLICY stage|promote');process.exitCode=2;}
  else {const result=await reviewFiles(root,policy,phase);console.log(JSON.stringify(result,null,2));process.exitCode=result.status==='blocked'?2:0;}
}
