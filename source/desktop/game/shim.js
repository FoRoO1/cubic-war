// Gives the game the "room" and "user" services it uses, backed by Steam lobbies and P2P.
window.DESKTOP = true;
(() => {
  const desk = window.desktop;
  const names = {};
  let me = null, current = null;
  desk.onPacket((from, text) => { if (current) current.receive(from, text); });

  async function join(code) {
    await desk.join(code);
    let ids = [], mine = {}, dead = false;
    const others = {}, peerFns = [], topics = {};
    const peers = () => ids.map(id => ({ peer: id, by: id, sameTab: id === me.id, presence: id === me.id ? mine : others[id] || {} }));
    const tell = () => peerFns.forEach(f => f({ peers: peers() }));
    const post = msg => desk.send(JSON.stringify(msg));
    async function refresh() {
      const next = await desk.members();
      if (dead) return;
      const joined = next.some(id => !ids.includes(id));
      const changed = joined || next.length !== ids.length;
      ids = next;
      for (const id in others) if (!ids.includes(id)) delete others[id];
      if (joined) post({ p: mine, n: me.name });
      if (changed) tell();
    }
    await refresh();
    const timer = setInterval(refresh, 500);
    const room = {
      peers,
      onPeers(fn) { peerFns.push(fn); setTimeout(tell); return () => {}; },
      on(topic, fn) { (topics[topic] = topics[topic] || []).push(fn); return () => {}; },
      async presence(patch) {
        mine = { ...mine };
        for (const k in patch) { if (patch[k] === null) delete mine[k]; else mine[k] = patch[k]; }
        post({ p: mine, n: me.name });
        tell();
      },
      async emit(topic, data) { post({ t: topic, d: data }); },
      async leave() { dead = true; clearInterval(timer); current = null; await desk.leave(); },
      receive(from, text) {
        let msg;
        try { msg = JSON.parse(text); } catch { return; }
        if (!msg || from === me.id) return;
        if (msg.p && typeof msg.p === 'object') { others[from] = msg.p; names[from] = String(msg.n || '').slice(0, 32); tell(); }
        else if (typeof msg.t === 'string') (topics[msg.t] || []).forEach(f => f({ peer: from, sameTab: false, data: msg.d }));
      }
    };
    current = room;
    return room;
  }

  window.claude = {
    async use(name) {
      me = me || await desk.me();
      if (!me) return null;
      if (name === 'room') return { join };
      if (name === 'user') return {
        me: async () => me,
        profiles: async ids => Object.fromEntries(ids.map(id => [id, { name: id === me.id ? me.name : names[id] || '' }]))
      };
      return null;
    }
  };
})();
