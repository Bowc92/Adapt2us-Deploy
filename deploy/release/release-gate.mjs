import { createHash, createPublicKey, verify } from 'node:crypto';

const SHA = /^[a-f0-9]{40}$/;
const HASH = /^[a-f0-9]{64}$/;
const NAME = /^[A-Za-z0-9_-]{1,64}$/;
const STAGE = ['mapping','build','behavior','security','license','identity','cost'];
const PROMOTE = [...STAGE,'staging','rollback','approval'];
const exact = (o, keys) => !!o && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).sort().join(',') === keys;
const matches = (re,value) => typeof value === 'string' && re.test(value);
const hash = x => createHash('sha256').update(x).digest('hex');

export function subjectDigest(s) {
  if (!exact(s,'artifact,commit,host,project,repository') || !matches(SHA,s.commit) || !matches(HASH,s.artifact) ||
      typeof s.repository !== 'string' || !/^[A-Za-z0-9_-]+\/[A-Za-z0-9_.-]+$/.test(s.repository) ||
      typeof s.host !== 'string' || !/^[a-z0-9-]+(?:\.[a-z0-9-]+)+$/.test(s.host) ||
      typeof s.project !== 'string' || !NAME.test(s.project)) throw Error('invalid_subject');
  return hash(JSON.stringify(['a2u-release-v1',s.repository,s.commit,s.artifact,s.host,s.project]));
}

export function signingBytes(a) {
  return Buffer.from(JSON.stringify(['a2u-attestation-v1',a.gate,a.signer,a.subject,a.evidence,a.result,a.issued,a.expires]),'utf8');
}

// Trust policy is independently configured by the release operator, never by a coding agent.
// Signature validity establishes provenance, not the truth of the underlying evidence.
export function assess(subject, attestations, policy, phase, now = Math.floor(Date.now()/1000)) {
  const blocked = reason => ({status:'blocked',blockers:[reason],executed:false,releaseAuthorized:false});
  try {
    if (!['stage','promote'].includes(phase) || !Number.isSafeInteger(now) || now<0) return blocked('invalid_phase_or_clock');
    const digest = subjectDigest(subject), required = phase === 'stage' ? STAGE : PROMOTE;
    if (!policy || policy.repository !== subject.repository || policy.host !== subject.host || policy.project !== subject.project || policy.additionalCostCents !== 0 || !matches(NAME,policy.author)) return blocked('untrusted_target_or_cost');
    if (!Array.isArray(attestations) || attestations.length>30 || !policy.signers || !policy.gates || Object.hasOwn(policy.signers,policy.author)) return blocked('invalid_trust_policy');
    const fingerprints = new Set(), keys = new Map();
    for (const gate of PROMOTE) {
      const signer = policy.gates[gate];
      if (!matches(NAME,signer) || !Object.hasOwn(policy.signers,signer) || keys.has(signer)) return blocked('nonindependent_signers');
      const key = createPublicKey(policy.signers[signer]);
      if (key.asymmetricKeyType !== 'ed25519') return blocked('unsupported_key');
      const fp = hash(key.export({type:'spki',format:'der'}));
      if (fingerprints.has(fp)) return blocked('reused_signing_key');
      fingerprints.add(fp); keys.set(signer,key);
    }
    const accepted = new Set();
    for (const a of attestations) {
      if (!exact(a,'evidence,expires,gate,issued,result,signature,signer,subject') || !PROMOTE.includes(a.gate) || accepted.has(a.gate) ||
          a.signer !== policy.gates[a.gate] || a.subject !== digest || !matches(HASH,a.evidence) || a.result !== 'pass' ||
          !Number.isSafeInteger(a.issued) || !Number.isSafeInteger(a.expires) || a.issued>now || a.expires<=now || a.expires-a.issued>86400 || a.issued<0 ||
          typeof a.signature !== 'string' || !/^[A-Za-z0-9_-]{86}$/.test(a.signature)) return blocked('invalid_attestation');
      const signature=Buffer.from(a.signature,'base64url');
      if (signature.toString('base64url')!==a.signature || !verify(null,signingBytes(a),keys.get(a.signer),signature)) return blocked('signature_invalid');
      accepted.add(a.gate);
    }
    const missing=required.filter(g=>!accepted.has(g));
    return {status:missing.length?'blocked':'ready_for_independent_review',blockers:missing.map(g=>'missing_'+g),subject:digest,phase,executed:false,releaseAuthorized:false};
  } catch { return blocked('invalid_evidence_or_policy'); }
}
