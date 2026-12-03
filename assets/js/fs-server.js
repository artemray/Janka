/* Письма, воспоминания и права дедичей — со своего сервера вместо Firestore (03.12.2026).
   Те же функции, что у модуля firebase-firestore.js, которыми пользуются pisma.js, vosp.js, nagrady.js, upravlenie.js:
   сайт подключает этот файл вместо Firestore, если задан window.JANKA_FS (firebase-config.js). Права — те же, что в
   firestore.rules, их проверяет сервер (server/zapis/fs.js); вход — тот же токен Firebase. */
const URL_FS = (window.JANKA_FS_API || 'https://api.jankaby.com/api/gas') + '/fs';

class Timestamp {
  constructor(ms) { this._ms = ms; this.seconds = Math.floor(ms / 1000); this.nanoseconds = (ms % 1000) * 1e6; }
  toDate() { return new Date(this._ms); }
  toMillis() { return this._ms; }
  valueOf() { return this._ms; }
  toJSON() { return { seconds: this.seconds, nanoseconds: this.nanoseconds }; }
  static now() { return new Timestamp(Date.now()); }
  static fromDate(d) { return new Timestamp(d.getTime()); }
}
const dec = (v) => {
  if (Array.isArray(v)) return v.map(dec);
  if (v && typeof v === 'object') {
    if (typeof v.__ts === 'number' && Object.keys(v).length === 1) return new Timestamp(v.__ts);
    const o = {}; Object.keys(v).forEach((k) => { o[k] = dec(v[k]); }); return o;
  }
  return v;
};
const enc = (v) => {
  if (v instanceof Timestamp) return { __ts: v._ms };
  if (v instanceof Date) return { __ts: v.getTime() };
  if (Array.isArray(v)) return v.map(enc);
  if (v && typeof v === 'object' && !v.__fs) { const o = {}; Object.keys(v).forEach((k) => { if (v[k] !== undefined) o[k] = enc(v[k]); }); return o; }
  return v;
};

async function token() {
  try { const ctx = await window.JankaReady; const u = ctx && ctx.auth && ctx.auth.currentUser; return u ? await u.getIdToken() : ''; } catch (e) { return ''; }
}
async function call(body) {
  const r = await fetch(URL_FS, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify(Object.assign({ token: await token() }, body)) });
  const j = await r.json();
  if (j.error) { const e = new Error(j.error.message || 'error'); e.code = j.error.code; throw e; }
  return j;
}

export function getFirestore(app) { return { app }; }
export function collection(db, name) { return { type: 'collection', col: name, id: name, path: name }; }
export function doc(db, col, id) {
  if (db && db.type === 'collection') { id = col; col = db.col; }
  return { type: 'document', col, id, path: col + '/' + id };
}
export function where(field, op, value) { return { field, op, value }; }
export function query(ref, ...cons) { return { type: 'query', col: ref.col, where: (ref.where || []).concat(cons.filter((c) => c && c.field)) }; }
export function serverTimestamp() { return { __fs: 'serverTimestamp' }; }
export function deleteField() { return { __fs: 'delete' }; }
export { Timestamp };

const snap = (id, data, col) => ({ id, ref: doc(null, col, id), exists: () => data != null, data: () => (data == null ? undefined : dec(data)), get: (k) => (data == null ? undefined : dec(data[k])) });

export async function getDocs(q) {
  const j = await call({ op: 'query', col: q.col, where: (q.where || []).map((w) => [w.field, w.op, enc(w.value)]) });
  const docs = j.docs.map((x) => snap(x.id, x.data, q.col));
  return { docs, size: docs.length, empty: !docs.length, forEach: (f) => docs.forEach(f) };
}
export async function getDoc(ref) { const j = await call({ op: 'get', col: ref.col, id: ref.id }); return snap(ref.id, j.exists ? j.data : null, ref.col); }
export async function addDoc(ref, data) { const j = await call({ op: 'add', col: ref.col, data: enc(data) }); return doc(null, ref.col, j.id); }
export async function setDoc(ref, data) { await call({ op: 'set', col: ref.col, id: ref.id, data: enc(data) }); }
export async function updateDoc(ref, data) { await call({ op: 'update', col: ref.col, id: ref.id, data: enc(data) }); }
export async function deleteDoc(ref) { await call({ op: 'delete', col: ref.col, id: ref.id }); }
