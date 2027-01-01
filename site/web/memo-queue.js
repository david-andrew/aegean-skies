// Only a memo the player explicitly chose to send enters the outbox.
// Reopening the same invitation unlocks the outbox after a reload.
// IndexedDB contains only ciphertext and one nonce per memo.
const enc = new TextEncoder();

async function storage(room, secret) {
  const material = await crypto.subtle.importKey("raw", enc.encode(secret), "HKDF", false, ["deriveKey"]);
  const key = await crypto.subtle.deriveKey({
    name: "HKDF", hash: "SHA-256", salt: enc.encode(room), info: enc.encode("Aegean Skies playtest outbox v1")
  }, material, {name:"AES-GCM", length:256}, false, ["encrypt", "decrypt"]);
  // A typo in the invitation should never block an existing outbox.
  const bucket = await crypto.subtle.digest("SHA-256", enc.encode("playtest outbox " + room + "." + secret));
  const id = Array.from(new Uint8Array(bucket), v => v.toString(16).padStart(2, "0")).join("");
  const db = await new Promise((resolve, reject) => {
    const req = indexedDB.open("aegean.voice." + id, 1);
    req.onupgradeneeded = () => req.result.createObjectStore("outbox", {autoIncrement:true});
    req.onsuccess = () => resolve(req.result);
    req.onerror = req.onblocked = () => reject(new Error("Storage unavailable"));
  });
  // Resolve only at commit. A quota failure can still follow a successful put.
  const use = (op, mode = "readonly") => new Promise((resolve, reject) => {
    const tx = db.transaction("outbox", mode);
    const req = op(tx.objectStore("outbox"));
    tx.oncomplete = () => resolve(req.result);
    tx.onabort = () => reject(tx.error);
  });
  return {
    async save(bytes) {
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const data = await crypto.subtle.encrypt({name:"AES-GCM", iv}, key, bytes);
      return use(s => s.add({iv, data}), "readwrite");
    },
    keys: () => use(s => s.getAllKeys()),
    async read(id) {
      const record = await use(s => s.get(id));
      if (!record) return null;  // another tab delivered this one
      const bytes = await crypto.subtle.decrypt({name:"AES-GCM", iv:record.iv}, key, record.data);
      return new Uint8Array(bytes);
    },
    erase: id => use(s => s.delete(id), "readwrite")
  };
}

export function outbox(room, secret, version, status) {
  let db, timer, working = false, delay = 12000;
  const todo = [];
  const ready = (async () => {
    try {
      db = await storage(room, secret);
      for (const id of await db.keys()) todo.push({id});
    } catch { db = null; }
  })();

  async function drain(immediate = false) {
    await ready;
    if (working || !todo.length || (document.hidden && !immediate)) return;
    working = true;
    clearTimeout(timer);
    try {
      status("sending", todo.length);
      const {sendMemo} = await import("./memo-room.js?v=" + version);
      while (todo.length) {
        const next = todo[0];
        const bytes = next.bytes || await db.read(next.id);
        if (bytes) {
          await sendMemo({room, secret, bytes});
          if (next.id != null) await db.erase(next.id);
        }
        todo.shift();
        delay = 12000;
        if (!todo.length) status("sent");
        else status("sending", todo.length);
      }
    } catch (e) {
      const temporary = todo.some(r => r.id == null);
      status(temporary ? "volatile" : "saved", todo.length, e.code);
      timer = setTimeout(drain, delay);
      delay = Math.min(120000, 2 * delay);
    } finally {
      working = false;
    }
  }

  window.addEventListener("online", () => drain());
  document.addEventListener("visibilitychange", () => drain());
  drain();
  return async bytes => {
    await ready;
    let id;
    if (db) {
      try { id = await db.save(bytes); } catch { /* Private mode or full disk */ }
    }
    todo.push(id == null ? {bytes} : {id});
    drain(true);
  };
}
