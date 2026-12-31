// Parties over WebRTC (PeerJS). The first player to claim a code relays messages to the others.
(() => {
  if (!window.Peer) return;
  window.PEERSHIM = true;
  const open = id => new Promise((ok, no) => {
    const peer = id ? new Peer(id, window.PEER_OPTIONS) : new Peer(window.PEER_OPTIONS);
    const timer = setTimeout(() => { peer.destroy(); no(new Error('timeout')); }, 12000);
    peer.on('open', () => { clearTimeout(timer); ok(peer); });
    peer.on('error', e => { clearTimeout(timer); if (!peer.open) { peer.destroy(); no(e); } });
  });

  async function join(code) {
    const hubId = 'cubicwar-' + code;
    let peer, hub = false;
    try { peer = await open(hubId); hub = true; }
    catch (e) { if (e.type !== 'unavailable-id') throw e; peer = await open(); }

    const me = peer.id, conns = new Map(), others = {}, peerFns = [], topics = {};
    let ids = [me], mine = {};
    const peers = () => ids.map(id => ({ peer: id, by: null, sameTab: id === me, presence: id === me ? mine : others[id] || {} }));
    const tell = () => peerFns.forEach(f => f({ peers: peers() }));
    const seen = new Map();
    let beat = 0;
    const quit = () => { clearInterval(beat); conns.clear(); peer.destroy(); };
    const post = (msg, except) => conns.forEach((c, id) => { if (id !== except && c.open) c.send(msg); });

    function receive(msg, from) {
      if (!msg || from === me) return;
      if (msg.k === 'p' && msg.p && typeof msg.p === 'object') { others[from] = msg.p; if (ids.includes(from)) tell(); }
      else if (msg.k === 't' && typeof msg.t === 'string') (topics[msg.t] || []).forEach(f => f({ peer: from, sameTab: false, data: msg.d }));
    }
    function roster() {
      ids = [me, ...conns.keys()];
      for (const id in others) if (!ids.includes(id)) delete others[id];
      post({ k: 'm', ids });
      tell();
    }

    if (hub) {
      peer.on('connection', c => {
        c.on('open', () => {
          if (conns.size >= 3) { c.close(); return; }
          conns.set(c.peer, c);
          seen.set(c.peer, Date.now());
          roster();
          c.send({ k: 'p', from: me, p: mine });
          for (const id in others) c.send({ k: 'p', from: id, p: others[id] });
        });
        c.on('data', msg => {
          seen.set(c.peer, Date.now());
          if (!conns.has(c.peer) || !msg || (msg.k !== 'p' && msg.k !== 't')) return;
          receive(msg, c.peer);
          post({ ...msg, from: c.peer }, c.peer);
        });
        const gone = () => { if (conns.delete(c.peer)) roster(); };
        c.on('close', gone);
        c.on('error', gone);
      });
    } else {
      const c = peer.connect(hubId, { reliable: true });
      await new Promise((ok, no) => {
        const timer = setTimeout(() => { peer.destroy(); no(new Error('timeout')); }, 12000);
        c.on('open', () => { clearTimeout(timer); ok(); });
      });
      conns.set(hubId, c);
      c.on('data', msg => {
        seen.set(hubId, Date.now());
        if (!msg || msg.k === 'h') return;
        if (msg.k === 'm' && Array.isArray(msg.ids)) { ids = msg.ids.includes(me) ? msg.ids : [me]; post({ k: 'p', p: mine }); tell(); }
        else receive(msg, msg.from);
      });
      const lost = () => { if (conns.delete(hubId)) { ids = [me]; tell(); } };
      c.on('close', lost);
      c.on('error', lost);
    }

    // A closed tab does not always close the connection, so drop anyone silent for 8 seconds.
    if (!hub) seen.set(hubId, Date.now());
    beat = setInterval(() => {
      post({ k: 'h' });
      if (hub && peer.disconnected && !peer.destroyed) peer.reconnect();
      conns.forEach((c, id) => {
        if (Date.now() - seen.get(id) < 8000) return;
        conns.delete(id);
        c.close();
        if (hub) roster(); else { ids = [me]; tell(); }
      });
    }, 2000);
    addEventListener('pagehide', quit);

    return {
      peers,
      onPeers(fn) { peerFns.push(fn); setTimeout(tell); return () => {}; },
      on(topic, fn) { (topics[topic] = topics[topic] || []).push(fn); return () => {}; },
      async presence(patch) {
        mine = { ...mine };
        for (const k in patch) { if (patch[k] === null) delete mine[k]; else mine[k] = patch[k]; }
        post({ k: 'p', from: me, p: mine });
        tell();
      },
      async emit(topic, data) { post({ k: 't', from: me, t: topic, d: data }); },
      async leave() { removeEventListener('pagehide', quit); quit(); }
    };
  }

  window.claude = {
    async use(name) {
      if (name === 'room') return { join };
      return null;
    }
  };
})();
