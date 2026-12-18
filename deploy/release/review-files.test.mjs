import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash,generateKeyPairSync,sign} from 'node:crypto';
import {mkdtemp,mkdir,writeFile,rm,symlink,rename} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {subjectDigest,signingBytes} from './release-gate.mjs';
import {reviewFiles} from './review-files.mjs';
const gates=['mapping','build','behavior','security','license','identity','cost','staging','rollback','approval'];
const now=1700000000,hash=x=>createHash('sha256').update(x).digest('hex');
async function fixture(t){
  const root=await mkdtemp(join(tmpdir(),'a2u-review-'));t.after(()=>rm(root,{recursive:true,force:true}));
  const policyPath=join(root,'trust.json');await mkdir(join(root,'evidence'));
  const artifact=Buffer.from('synthetic build artifact');await writeFile(join(root,'artifact.bin'),artifact);
  const s={repository:'Fixture/repo',commit:'a'.repeat(40),artifact:hash(artifact),host:'example.invalid',project:'fixture'};
  const p={repository:s.repository,host:s.host,project:s.project,additionalCostCents:0,author:'coding-agent',gates:{},signers:{}};
  const a=[];
  for(const g of gates){const signer='reviewer-'+g,k=generateKeyPairSync('ed25519');p.gates[g]=signer;p.signers[signer]=k.publicKey.export({type:'spki',format:'pem'});const content=JSON.stringify({fixture:g});await writeFile(join(root,'evidence',g+'.json'),content);const r={gate:g,signer,subject:subjectDigest(s),evidence:hash(content),result:'pass',issued:now-10,expires:now+60};a.push({...r,signature:sign(null,signingBytes(r),k.privateKey).toString('base64url')});}
  await writeFile(join(root,'subject.json'),JSON.stringify(s));await writeFile(join(root,'attestations.json'),JSON.stringify(a));await writeFile(policyPath,JSON.stringify(p));
  return {root,policyPath,a,run:()=>reviewFiles(root,policyPath,'promote',now)};
}
test('checks actual artifact and evidence bytes',async t=>{const f=await fixture(t),r=await f.run();assert.equal(r.status,'ready_for_independent_review');assert.equal(r.artifactBytesVerified,true);assert.equal(r.evidenceBytesVerified,true);assert.equal(r.releaseAuthorized,false);});
test('rejects replaced artifact despite valid signatures',async t=>{const f=await fixture(t);await writeFile(join(f.root,'artifact.bin'),'changed');assert.deepEqual((await f.run()).blockers,['artifact_digest_mismatch']);});
test('rejects replaced evidence despite valid signatures',async t=>{const f=await fixture(t);await writeFile(join(f.root,'evidence','behavior.json'),'changed');assert.deepEqual((await f.run()).blockers,['evidence_digest_mismatch_behavior']);});
test('missing evidence blocks review',async t=>{const f=await fixture(t);await rm(join(f.root,'evidence','rollback.json'));const r=await f.run();assert.equal(r.status,'blocked');assert.ok(!Object.hasOwn(r,'receipt'));});
test('portable observation omits target, raw evidence and approval data',async t=>{
  const f=await fixture(t);
  for (const phase of ['stage','promote']) {
    const r=await reviewFiles(f.root,f.policyPath,phase,now);
    assert.match(r.subject,/^[a-f0-9]{64}$/);
    assert.deepEqual(r.receipt,{format:'adapt2us.artifact-observation.v1',phase,subject:r.subject,
      commit:'a'.repeat(40),artifact:hash('synthetic build artifact'),releaseAuthorized:false,executed:false});
  }
});
test('rejects symlink artifact',async t=>{
  const f=await fixture(t);
  // Use identical content so the digest alone cannot cause the rejection.
  await rename(join(f.root,'artifact.bin'),join(f.root,'original.bin'));
  try {
    await symlink(join(f.root,'original.bin'),join(f.root,'artifact.bin'));
  } catch(e) {
    if(process.platform==='win32' && e.code==='EPERM') return t.skip('File symlink permission unavailable');
    throw e;
  }
  assert.equal((await f.run()).status,'blocked');
});
test('rejects redirected evidence directories even with all the correct bytes',async t=>{
  const f=await fixture(t);
  const real=join(f.root,'original'), path=join(f.root,'evidence');
  await rename(path,real);
  await symlink(real,path,process.platform==='win32'?'junction':'dir');
  assert.deepEqual((await f.run()).blockers,['invalid_evidence_directory']);
});
test('no behavior attestation blocks even when file exists',async t=>{const f=await fixture(t);await writeFile(join(f.root,'attestations.json'),JSON.stringify(f.a.filter(a=>a.gate!=='behavior')));assert.deepEqual((await f.run()).blockers,['missing_behavior']);});
