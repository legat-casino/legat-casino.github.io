// in-memory Firestore/Auth/Functions mock for screenshots
const DB = window.__DB || (window.__DB = {});
const listeners = [];
const UID = window.__UID || 'me';
export const initializeApp = () => ({});
export const getAuth = () => ({ currentUser: { uid: UID, email: 'test@example.com' } });
export class GoogleAuthProvider {}
export const signInWithPopup = async () => {}, signInWithRedirect = async () => {}, getRedirectResult = async () => null, signOut = async () => {};
export const onAuthStateChanged = (a, cb) => { setTimeout(() => cb({ uid: UID, email: 'test@example.com', emailVerified: true, displayName: 'Test' }), 0); return () => {}; };
export const initializeFirestore = () => ({});
export const doc = (_, ...parts) => ({ type: 'doc', path: parts.join('/'), id: parts[parts.length - 1] });
export const collection = (_, ...parts) => ({ type: 'col', path: parts.join('/') });
export const where = (f, op, v) => ({ w: [f, op, v] });
export const orderBy = (f, d) => ({ o: [f, d] });
export const limit = n => ({ l: n });
export const documentId = () => '__id__';
export const query = (c, ...cs) => ({ type: 'q', path: c.path, cs });
const get = (o, f) => f.split('.').reduce((a, k) => a == null ? a : a[k], o);
const snapDoc = path => { const d = DB[path]; return { id: path.split('/').pop(), exists: () => d !== undefined, data: () => d === undefined ? undefined : JSON.parse(JSON.stringify(d)), metadata: { hasPendingWrites: false, fromCache: false } }; };
function runQ(q){
  let docs = Object.keys(DB).filter(k => k.startsWith(q.path + '/') && k.split('/').length === q.path.split('/').length + 1).map(k => snapDoc(k));
  for (const c of q.cs || []){
    if (c.w){ const [f, op, v] = c.w; docs = docs.filter(s => { const x = f === '__id__' ? s.id : get(s.data(), f); return op === '==' ? x === v : op === 'array-contains' ? (x || []).includes(v) : op === 'in' ? v.includes(x) : op === '>=' ? x >= v : op === '>' ? x > v : op === '<' ? x < v : true; }); }
    if (c.o){ const [f, d] = c.o; docs.sort((a, b) => ((get(a.data(), f) > get(b.data(), f)) ? 1 : -1) * (d === 'desc' ? -1 : 1)); }
    if (c.l) docs = docs.slice(0, c.l);
  }
  return { docs, empty: !docs.length, size: docs.length, forEach: f => docs.forEach(f), docChanges: () => docs.map(d => ({ type: 'added', doc: d })), metadata: { hasPendingWrites: false, fromCache: false } };
}
export const getDoc = async r => { if (r.path === 'meta/admin' && !window.__ADMIN) throw Object.assign(new Error('denied'), { code: 'permission-denied' }); return snapDoc(r.path); };
export const getDocFromServer = getDoc;
export const getDocs = async q => runQ(q.type === 'col' ? { path: q.path, cs: [] } : q);
function fire(){ for (const l of listeners) l(); }
export const onSnapshot = (r, cb) => { const l = () => { try { cb(r.type === 'doc' ? snapDoc(r.path) : runQ(r.type === 'col' ? { path: r.path, cs: [] } : r)); } catch (e) { console.error(e); } }; listeners.push(l); setTimeout(l, 0); return () => { const i = listeners.indexOf(l); if (i >= 0) listeners.splice(i, 1); }; };
const merge = (path, data) => { DB[path] = { ...(DB[path] || {}), ...JSON.parse(JSON.stringify(data)) }; };
export const setDoc = async (r, data, o) => { if (o?.merge) merge(r.path, data); else DB[r.path] = JSON.parse(JSON.stringify(data)); setTimeout(fire, 0); };
export const updateDoc = async (r, data) => { merge(r.path, data); setTimeout(fire, 0); };
export const deleteDoc = async r => { delete DB[r.path]; setTimeout(fire, 0); };
export const addDoc = async (c, data) => { const id = Math.random().toString(36).slice(2); DB[c.path + '/' + id] = data; setTimeout(fire, 0); return { id }; };
export const runTransaction = async (_, fn) => fn({ get: async r => snapDoc(r.path), set: (r, d) => { DB[r.path] = d; }, update: (r, d) => merge(r.path, d), delete: r => { delete DB[r.path]; } });
export const serverTimestamp = () => Date.now(), increment = n => n, disableNetwork = async () => {}, enableNetwork = async () => {};
export const getFunctions = () => ({});
export const httpsCallable = (_, name) => async data => ({ data: await (window.__CALL ? window.__CALL(name, data) : { out: {}, doc: {} }) });
export const createUserWithEmailAndPassword = async () => {}, signInWithEmailAndPassword = async () => {}, sendPasswordResetEmail = async () => {}, updateProfile = async () => {}, linkWithCredential = async () => {}, reauthenticateWithPopup = async () => {}, linkWithPopup = async () => {};
export const EmailAuthProvider = { credential: () => ({}) };

window.__FIRE = fire;
