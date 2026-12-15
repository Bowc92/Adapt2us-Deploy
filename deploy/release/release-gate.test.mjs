import { test } from 'node:test';
import assert from 'node:assert/strict';
import { generateKeyPairSync, sign } from 'node:crypto';
import { assess, subjectDigest, signingBytes } from './release-gate.mjs';
const gates=['mapping','build','behavior','security','license','identity','cost','staging','rollback','approval'];
const now=1700000000;
function fixture(){
  const s={repository:'Fixture/repo',commit:'a'.repeat(40),artifact:'b'.repeat(64),host:'example.invalid',project:'fixture'};
  const p={repository:s.repository,host:s.host,project:s.project,additionalCostCents:0,author:'coding-agent',gates:{},signers:{}};
  const keys={};
  const attestations=gates.map(g=>{const signer='reviewer-'+g;const k=generateKeyPairSync('ed25519');keys[g]=k.privateKey;p.gates[g]=signer;p.signers[signer]=k.publicKey.export({type:'spki',format:'pem'});const a={gate:g,signer,subject:subjectDigest(s),evidence:'c'.repeat(64),result:'pass',issued:now-10,expires:now+60};return {...a,signature:sign(null,signingBytes(a),k.privateKey).toString('base64url')};});
  return {s,p,a:attestations,keys};
}
const run=(f,phase='promote')=>assess(f.s,f.a,f.p,phase,now);
const cases={
 'all valid signatures permit review only':f=>{const r=run(f);assert.equal(r.status,'ready_for_independent_review');assert.equal(r.releaseAuthorized,false);assert.equal(r.executed,false);},
 'stage differs from promotion':f=>{f.a=f.a.slice(0,7);assert.equal(run(f,'stage').status,'ready_for_independent_review');assert.deepEqual(run(f).blockers,['missing_staging','missing_rollback','missing_approval']);},
 'unsigned gate is rejected':f=>{delete f.a[0].signature;assert.equal(run(f).status,'blocked');},
 'modified evidence invalidates signature':f=>{f.a[0].evidence='d'.repeat(64);assert.deepEqual(run(f).blockers,['signature_invalid']);},
 'changed artifact cannot reuse evidence':f=>{f.s.artifact='d'.repeat(64);assert.equal(run(f).status,'blocked');},
 'changed commit cannot reuse evidence':f=>{f.s.commit='d'.repeat(40);assert.equal(run(f).status,'blocked');},
 'changed target is blocked':f=>{f.s.host='other.invalid';assert.equal(run(f).status,'blocked');},
 'coding agent cannot be trusted reviewer':f=>{f.p.author=f.p.gates.build;assert.equal(run(f).status,'blocked');},
 'reused signer identity rejected':f=>{f.p.gates.security=f.p.gates.build;assert.deepEqual(run(f).blockers,['nonindependent_signers']);},
 'reused public key rejected':f=>{f.p.signers[f.p.gates.security]=f.p.signers[f.p.gates.build];assert.deepEqual(run(f).blockers,['reused_signing_key']);},
 'expired evidence rejected even when correctly signed':f=>{const a=f.a[0];a.expires=now-1;a.signature=sign(null,signingBytes(a),f.keys.mapping).toString('base64url');assert.equal(run(f).status,'blocked');},
 'duplicate gate rejected':f=>{f.a.push(f.a[0]);assert.equal(run(f).status,'blocked');},
 'paid deployment blocked':f=>{f.p.additionalCostCents=1;assert.equal(run(f).status,'blocked');},
 'missing behavior test blocked':f=>{f.a=f.a.filter(a=>a.gate!=='behavior');assert.deepEqual(run(f).blockers,['missing_behavior']);},
 'extra approval field cannot grant authority':f=>{f.a[0].releaseAuthorized=true;assert.equal(run(f).status,'blocked');},
 'nonstring digest rejected':f=>{f.s.artifact=[f.s.artifact];assert.equal(run(f).status,'blocked');},
 'invalid policy fails closed':f=>{f.p.signers[f.p.gates.build]='not a key';assert.equal(run(f).status,'blocked');}
};
for(const [name,fn] of Object.entries(cases))test(name,()=>fn(fixture()));
