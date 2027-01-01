import { initializeApp } from 'firebase/app';
import {
  getAuth,
  GoogleAuthProvider,
  onAuthStateChanged,
  signInWithPopup,
  signOut as fbSignOut,
} from 'firebase/auth';
import {
  collection,
  deleteDoc,
  doc,
  getDoc,
  getFirestore,
  onSnapshot,
  query,
  serverTimestamp,
  setDoc,
  updateDoc,
  where,
} from 'firebase/firestore';
import firebaseConfig from '../firebase-applet-config.json';

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app, firebaseConfig.firestoreDatabaseId);

export const OperationType = {
  CREATE: 'create',
  UPDATE: 'update',
  DELETE: 'delete',
  LIST: 'list',
  GET: 'get',
  WRITE: 'write',
};

export function handleFirestoreError(error, operationType, path) {
  const u = auth.currentUser;
  const errInfo = {
    error: error instanceof Error ? error.message : String(error),
    operationType,
    path,
    authInfo: {
      userId: u ? u.uid : null,
      email: u ? u.email : null,
      emailVerified: u ? u.emailVerified : null,
      isAnonymous: u ? u.isAnonymous : null,
      tenantId: u ? u.tenantId : null,
      providerInfo: u && u.providerData
        ? u.providerData.map((p) => ({ providerId: p.providerId, email: p.email }))
        : [],
    },
  };
  console.error('Firestore Error: ', JSON.stringify(errInfo));
  throw new Error(JSON.stringify(errInfo));
}

function getStandaloneUrl() {
  const url = new URL(window.location.href);
  if (url.hostname === '127.0.0.1') {
    url.hostname = 'localhost';
  }
  return url;
}

function isEmbeddedPreview() {
  try {
    return window.self !== window.top;
  } catch {
    return true;
  }
}

let unsubs = [];
let currentUser = null;
let authNeedsBrowserLink = false;
let authErrorMsg = '';
let cachedCreatedAt = {
  progress: null,
  flashcards: {},
  books: {},
  lessons: {},
};

function clearListeners() {
  for (const fn of unsubs) {
    try { fn(); } catch {}
  }
  unsubs = [];
}

function notifyApp(eventName, payload) {
  if (typeof window.__onEngMasterCloudEvent === 'function') {
    window.__onEngMasterCloudEvent(eventName, payload);
  }
}

function safeId(prefix, raw) {
  const clean = String(raw || '').trim().toLowerCase().replace(/[^a-z0-9_-]/g, '_').slice(0, 64);
  return `${prefix}_${clean || Date.now()}`;
}

async function signInWithGoogle() {
  const standaloneUrl = getStandaloneUrl();
  if (window.location.hostname === '127.0.0.1') {
    window.location.replace(standaloneUrl.toString());
    return null;
  }
  if (isEmbeddedPreview()) {
    authNeedsBrowserLink = true;
    authErrorMsg = 'សូមបើកកម្មវិធីក្នុង Browser ពេញ ដើម្បីចូលគណនី Google';
    notifyApp('auth', getAuthState());
    return null;
  }
  try {
    authNeedsBrowserLink = false;
    authErrorMsg = '';
    const provider = new GoogleAuthProvider();
    const result = await signInWithPopup(auth, provider);
    currentUser = result.user;
    notifyApp('auth', getAuthState());
    return result.user;
  } catch (err) {
    const code = err && err.code ? err.code : '';
    if (
      code === 'auth/popup-blocked' ||
      code === 'auth/popup-closed-by-user' ||
      code === 'auth/cancelled-popup-request' ||
      code === 'auth/unauthorized-domain'
    ) {
      authNeedsBrowserLink = true;
      authErrorMsg = code === 'auth/unauthorized-domain'
        ? 'Domain នេះកំពុងធ្វើបច្ចុប្បន្នភាពសិទ្ធិ (រង់ចាំ ~៦០ វិនាទី រួច Refresh)'
        : 'សូមបើកក្នុង Browser ពេញ ឬអនុញ្ញាត Popup ដើម្បីចូលគណនី Google';
    } else {
      authErrorMsg = err instanceof Error ? err.message : String(err);
    }
    notifyApp('auth', getAuthState());
    return null;
  }
}

async function ensureSignedIn() {
  if (auth.currentUser) return auth.currentUser;
  return await signInWithGoogle();
}

async function signOut() {
  clearListeners();
  await fbSignOut(auth);
  currentUser = null;
  authNeedsBrowserLink = false;
  authErrorMsg = '';
  cachedCreatedAt = { progress: null, flashcards: {}, books: {}, lessons: {} };
  notifyApp('auth', getAuthState());
}

function getAuthState() {
  return {
    ready: true,
    user: currentUser
      ? {
          uid: currentUser.uid,
          displayName: (currentUser.displayName || 'Learner').slice(0, 100),
          email: currentUser.email || '',
          photoURL: currentUser.photoURL || '',
        }
      : null,
    isEmbedded: isEmbeddedPreview(),
    needsBrowserLink: authNeedsBrowserLink || isEmbeddedPreview(),
    standaloneUrl: getStandaloneUrl().toString(),
    errorMsg: authErrorMsg,
  };
}

function clampString(val, maxLen) {
  return String(val || '').slice(0, maxLen);
}

async function saveProgress(stateSnap) {
  const user = await ensureSignedIn();
  if (!user) return false;
  const path = `learnerProgress/${user.uid}`;
  const bookProg = {};
  const rawBP = stateSnap.bookProgress || {};
  for (const k of Object.keys(rawBP).slice(0, 80)) {
    const v = Number(rawBP[k]);
    if (Number.isFinite(v) && v >= 0 && v <= 5000) {
      bookProg[clampString(k, 40)] = Math.floor(v);
    }
  }
  const ref = doc(db, 'learnerProgress', user.uid);
  const mutableFields = {
    displayName: clampString(user.displayName || 'Learner', 100),
    xp: Math.max(0, Math.min(1000000, Math.floor(Number(stateSnap.xp) || 0))),
    streak: Math.max(0, Math.min(36500, Math.floor(Number(stateSnap.streak) || 1))),
    kidStars: Math.max(0, Math.min(100000, Math.floor(Number(stateSnap.kidStars) || 0))),
    accent: stateSnap.accent === 'en-GB' ? 'en-GB' : 'en-US',
    speed: Math.max(0.5, Math.min(2.0, Number(stateSnap.speed) || 1.0)),
    completedIds: Array.isArray(stateSnap.completedIds)
      ? stateSnap.completedIds.slice(0, 180).map((s) => clampString(s, 64))
      : [],
    bookmarkedIds: Array.isArray(stateSnap.bookmarkedIds)
      ? stateSnap.bookmarkedIds.slice(0, 180).map((s) => clampString(s, 64))
      : [],
    bookProgress: bookProg,
    updatedAt: serverTimestamp(),
  };
  try {
    const existing = cachedCreatedAt.progress ? { exists: () => true } : await getDoc(ref);
    if (existing.exists()) {
      await updateDoc(ref, mutableFields);
    } else {
      await setDoc(ref, { ...mutableFields, ownerId: user.uid, createdAt: serverTimestamp() });
    }
    return true;
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

async function upsertFlashcard(card) {
  const user = await ensureSignedIn();
  if (!user) return null;
  const docId = card.cloudId || safeId(user.uid.slice(0, 12), card.en);
  const path = `flashcards/${docId}`;
  const ref = doc(db, 'flashcards', docId);
  const mutableFields = {
    en: clampString(card.en, 300),
    kh: clampString(card.kh, 400),
    ipa: clampString(card.ipa, 200),
    note: clampString(card.note, 600),
    level: clampString(card.level || 'A1', 20),
    intervalDays: Math.max(0, Math.min(3650, Math.floor(Number(card.intervalDays) || 1))),
    nextReviewAt: Math.max(0, Math.floor(Number(card.nextReviewAt) || Date.now())),
    updatedAt: serverTimestamp(),
  };
  try {
    const existing = cachedCreatedAt.flashcards[docId] ? { exists: () => true } : await getDoc(ref);
    if (existing.exists()) {
      await updateDoc(ref, mutableFields);
    } else {
      await setDoc(ref, { ...mutableFields, ownerId: user.uid, createdAt: serverTimestamp() });
    }
    return docId;
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

async function deleteFlashcard(docId) {
  const user = await ensureSignedIn();
  if (!user || !docId) return false;
  const path = `flashcards/${docId}`;
  try {
    await deleteDoc(doc(db, 'flashcards', docId));
    delete cachedCreatedAt.flashcards[docId];
    return true;
  } catch (err) {
    handleFirestoreError(err, OperationType.DELETE, path);
  }
}

async function createCustomBook(book) {
  const user = await ensureSignedIn();
  if (!user) return null;
  const docId = book.cloudId || safeId(`${user.uid.slice(0, 10)}_bk`, `${Date.now()}`);
  const path = `customBooks/${docId}`;
  const allowedCats = ['english', 'conversation', 'trading', 'classic'];
  const cat = allowedCats.includes(book.category) ? book.category : 'english';
  const pages = (Array.isArray(book.pages) ? book.pages : []).slice(0, 40).map((p, idx) => ({
    chapter: clampString(p.chapter || `Page ${idx + 1}`, 60),
    headingEn: clampString(p.headingEn || `Part ${idx + 1}`, 120),
    headingKh: clampString(p.headingKh || `ទំព័រទី ${idx + 1}`, 120),
    bodyEn: clampString(p.bodyEn, 2500),
    bodyKh: clampString(p.bodyKh, 2500),
    noteKh: clampString(p.noteKh, 400),
  }));
  const payload = {
    ownerId: user.uid,
    titleEn: clampString(book.titleEn, 150),
    titleKh: clampString(book.titleKh || book.titleEn, 150),
    category: cat,
    level: clampString(book.level || 'A1', 20),
    pages,
    createdAt: cachedCreatedAt.books[docId] || serverTimestamp(),
    updatedAt: serverTimestamp(),
  };
  try {
    await setDoc(doc(db, 'customBooks', docId), payload);
    return docId;
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

async function deleteCustomBook(docId) {
  const user = await ensureSignedIn();
  if (!user || !docId) return false;
  const path = `customBooks/${docId}`;
  try {
    await deleteDoc(doc(db, 'customBooks', docId));
    delete cachedCreatedAt.books[docId];
    return true;
  } catch (err) {
    handleFirestoreError(err, OperationType.DELETE, path);
  }
}

async function createCustomLesson(lesson) {
  const user = await ensureSignedIn();
  if (!user) return null;
  const docId = lesson.cloudId || safeId(`${user.uid.slice(0, 10)}_ls`, `${Date.now()}`);
  const path = `customLessons/${docId}`;
  const examples = (Array.isArray(lesson.examples) ? lesson.examples : []).slice(0, 15).map((ex) => ({
    en: clampString(ex.en, 300),
    ipa: clampString(ex.ipa, 200),
    kh: clampString(ex.kh, 400),
    grammarNote: clampString(ex.grammarNote, 400),
  }));
  const payload = {
    ownerId: user.uid,
    level: clampString(lesson.level || 'A1', 20),
    category: clampString(lesson.category || 'Custom', 40),
    titleEn: clampString(lesson.titleEn, 150),
    titleKh: clampString(lesson.titleKh || lesson.titleEn, 150),
    summaryKh: clampString(lesson.summaryKh, 500),
    formula: clampString(lesson.formula, 200),
    explanationKh: clampString(lesson.explanationKh, 1500),
    examples,
    createdAt: cachedCreatedAt.lessons[docId] || serverTimestamp(),
    updatedAt: serverTimestamp(),
  };
  try {
    await setDoc(doc(db, 'customLessons', docId), payload);
    return docId;
  } catch (err) {
    handleFirestoreError(err, OperationType.WRITE, path);
  }
}

async function deleteCustomLesson(docId) {
  const user = await ensureSignedIn();
  if (!user || !docId) return false;
  const path = `customLessons/${docId}`;
  try {
    await deleteDoc(doc(db, 'customLessons', docId));
    delete cachedCreatedAt.lessons[docId];
    return true;
  } catch (err) {
    handleFirestoreError(err, OperationType.DELETE, path);
  }
}

// Attach authenticated real-time Firestore listeners only after sign-in
onAuthStateChanged(auth, (user) => {
  clearListeners();
  currentUser = user;
  cachedCreatedAt = { progress: null, flashcards: {}, books: {}, lessons: {} };
  notifyApp('auth', getAuthState());

  if (!user) return;

  const progressPath = `learnerProgress/${user.uid}`;
  unsubs.push(
    onSnapshot(
      doc(db, 'learnerProgress', user.uid),
      (snap) => {
        if (snap.exists()) {
          const d = snap.data();
          cachedCreatedAt.progress = d.createdAt || null;
          notifyApp('progress', d);
        }
      },
      (err) => handleFirestoreError(err, OperationType.GET, progressPath)
    )
  );

  unsubs.push(
    onSnapshot(
      query(collection(db, 'flashcards'), where('ownerId', '==', user.uid)),
      (snap) => {
        const cards = [];
        snap.forEach((docSnap) => {
          const d = docSnap.data();
          cachedCreatedAt.flashcards[docSnap.id] = d.createdAt || null;
          cards.push({
            id: docSnap.id,
            cloudId: docSnap.id,
            en: d.en,
            kh: d.kh,
            ipa: d.ipa,
            note: d.note,
            level: d.level,
            intervalDays: d.intervalDays,
            nextReviewAt: d.nextReviewAt,
          });
        });
        notifyApp('flashcards', cards);
      },
      (err) => handleFirestoreError(err, OperationType.LIST, 'flashcards')
    )
  );

  unsubs.push(
    onSnapshot(
      query(collection(db, 'customBooks'), where('ownerId', '==', user.uid)),
      (snap) => {
        const books = [];
        snap.forEach((docSnap) => {
          const d = docSnap.data();
          cachedCreatedAt.books[docSnap.id] = d.createdAt || null;
          books.push({
            id: docSnap.id,
            cloudId: docSnap.id,
            num: 16 + books.length,
            category: d.category,
            level: d.level,
            color: 'var(--chart-5)',
            titleEn: d.titleEn,
            titleKh: d.titleKh,
            subtitleKh: `សៀវភៅផ្ទាល់ខ្លួន • ${(d.pages || []).length} ទំព័រ`,
            pages: (d.pages || []).map((p) => ({ ...p, vocab: [] })),
            isCustom: true,
          });
        });
        notifyApp('customBooks', books);
      },
      (err) => handleFirestoreError(err, OperationType.LIST, 'customBooks')
    )
  );

  unsubs.push(
    onSnapshot(
      query(collection(db, 'customLessons'), where('ownerId', '==', user.uid)),
      (snap) => {
        const lessons = [];
        snap.forEach((docSnap) => {
          const d = docSnap.data();
          cachedCreatedAt.lessons[docSnap.id] = d.createdAt || null;
          lessons.push({
            id: docSnap.id,
            cloudId: docSnap.id,
            level: d.level,
            category: d.category,
            titleEn: d.titleEn,
            titleKh: d.titleKh,
            summaryKh: d.summaryKh,
            formula: d.formula,
            explanationKh: d.explanationKh,
            markers: [],
            examples: d.examples || [],
            tipKh: 'មេរៀនផ្ទាល់ខ្លួនដែលបានរក្សាទុកក្នុងគណនីរបស់បង។',
            isCustom: true,
          });
        });
        notifyApp('customLessons', lessons);
      },
      (err) => handleFirestoreError(err, OperationType.LIST, 'customLessons')
    )
  );
});

window.EngMasterCloud = {
  signIn: signInWithGoogle,
  signOut,
  getAuthState,
  saveProgress,
  upsertFlashcard,
  deleteFlashcard,
  createCustomBook,
  deleteCustomBook,
  createCustomLesson,
  deleteCustomLesson,
};

notifyApp('auth', getAuthState());
