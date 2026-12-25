import {FormEvent, useEffect, useMemo, useState} from 'react';
import {
  clearApiKey,
  fetchMap,
  fetchMemory,
  fetchNeighbors,
  readApiKey,
  searchMemories,
  writeApiKey,
} from './api';
import MapCanvas from './MapCanvas';
import {allMemories, blobsFor, findSelection, nextLevel} from './mapLayout';
import type {
  KnowledgeMap,
  Level,
  MemoryDetail,
  MemoryPreview,
  NeighborPayload,
  Selection,
} from './types';

const LEVELS: Level[] = ['domains', 'subdomains', 'types', 'memories'];
const TAXONOMIES = ['episodic', 'semantic', 'procedural', 'sensory'];

export default function App() {
  const [apiKey, setApiKey] = useState(readApiKey);
  const [draftKey, setDraftKey] = useState('');
  const [taxonomy, setTaxonomy] = useState('');
  const [map, setMap] = useState<KnowledgeMap | null>(null);
  const [level, setLevel] = useState<Level>('domains');
  const [focus, setFocus] = useState<Selection | null>(null);
  const [query, setQuery] = useState('');
  const [error, setError] = useState('');
  const [detail, setDetail] = useState<MemoryDetail | null>(null);
  const [neighbors, setNeighbors] = useState<NeighborPayload | null>(null);
  const [searchHits, setSearchHits] = useState<MemoryPreview[]>([]);

  useEffect(() => {
    if (!apiKey) {
      return;
    }
    let cancelled = false;
    setError('');
    fetchMap(apiKey, taxonomy || undefined)
      .then((payload) => {
        if (!cancelled) {
          setMap(payload);
          setFocus(null);
          setLevel('domains');
        }
      })
      .catch((err: Error) => {
        if (!cancelled) {
          setError(err.message);
          if (err.message.toLowerCase().includes('api key')) {
            clearApiKey();
            setApiKey('');
          }
        }
      });
    return () => {
      cancelled = true;
    };
  }, [apiKey, taxonomy]);

  useEffect(() => {
    if (!apiKey || focus?.kind !== 'memory') {
      setDetail(null);
      setNeighbors(null);
      return;
    }
    const id = focus.memory.id;
    Promise.all([fetchMemory(apiKey, id), fetchNeighbors(apiKey, id)])
      .then(([memory, related]) => {
        setDetail(memory);
        setNeighbors(related);
      })
      .catch((err: Error) => setError(err.message));
  }, [apiKey, focus]);

  const memories = useMemo(() => allMemories(map?.domains || []), [map]);
  const highlight = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) {
      return new Set<string>();
    }
    const ids = new Set<string>();
    for (const memory of memories) {
      const hay = `${memory.title} ${memory.primary_type} ${memory.category || ''}`.toLowerCase();
      if (hay.includes(needle)) {
        ids.add(memory.id);
      }
    }
    for (const domain of map?.domains || []) {
      if (domain.label.toLowerCase().includes(needle)) {
        ids.add(domain.id);
      }
    }
    return ids;
  }, [map, memories, query]);

  const blobs = blobsFor(map?.domains || [], level, focus);
  const edges =
    focus?.kind === 'memory' && neighbors
      ? neighbors.neighbors
          .filter((item) => blobs.some((blob) => blob.id === item.id))
          .map((item) => ({from: focus.memory.id, to: item.id}))
      : [];

  function onGate(event: FormEvent) {
    event.preventDefault();
    writeApiKey(draftKey);
    setApiKey(draftKey.trim());
  }

  function pick(id: string) {
    const selected = findSelection(map?.domains || [], id);
    if (!selected) {
      return;
    }
    setFocus(selected);
    if (selected.kind !== 'memory') {
      setLevel(nextLevel(level === 'memories' ? 'types' : level));
    } else {
      setLevel('memories');
    }
  }

  async function runSearch(event: FormEvent) {
    event.preventDefault();
    if (!apiKey || !query.trim()) {
      return;
    }
    try {
      const payload = await searchMemories(apiKey, query.trim(), taxonomy || undefined);
      setSearchHits(payload.results || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed');
    }
  }

  if (!apiKey) {
    return (
      <form className="gate" onSubmit={onGate}>
        <img src="/face/dapp-face.svg" alt="DAPP Face" width={64} height={64} />
        <h1>Knowledge Explorer</h1>
        <p className="muted">Paste DAPP_API_KEY to open the memory map.</p>
        <label htmlFor="api-key">API key</label>
        <input
          id="api-key"
          type="password"
          value={draftKey}
          onChange={(event) => setDraftKey(event.target.value)}
          autoComplete="off"
        />
        <p>
          <button className="primary" type="submit">
            Open map
          </button>
        </p>
      </form>
    );
  }

  return (
    <div className="app">
      <header className="topbar">
        <img src="/face/dapp-face.svg" alt="DAPP Face" />
        <h1>Knowledge Explorer</h1>
        <span className="muted">{map ? `${map.memory_count} memories` : 'Loading map'}</span>
      </header>
      <div className="workspace">
        <aside className="rail">
          <form onSubmit={runSearch}>
            <label htmlFor="find">Find memory, type…</label>
            <input
              id="find"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </form>
          <div className="chips">
            <button
              className={`chip ${taxonomy === '' ? 'active' : ''}`}
              type="button"
              onClick={() => setTaxonomy('')}
            >
              All
            </button>
            {TAXONOMIES.map((item) => (
              <button
                key={item}
                className={`chip ${taxonomy === item ? 'active' : ''}`}
                type="button"
                onClick={() => setTaxonomy(item)}
              >
                {item}
              </button>
            ))}
          </div>
          <p className="muted">
            Domains come from embedding clusters. Types come from ontology tags
            or category.
          </p>
          {searchHits.length > 0 && (
            <ul className="list">
              {searchHits.map((hit) => (
                <li key={hit.id}>
                  <button type="button" onClick={() => pick(hit.id)}>
                    {hit.content || hit.id}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>
        <section className="stage">
          <div className="levels">
            {LEVELS.map((item) => (
              <button
                key={item}
                className={level === item ? 'active' : ''}
                type="button"
                onClick={() => setLevel(item)}
              >
                {item}
              </button>
            ))}
          </div>
          {error && <div className="notice">{error}</div>}
          {map && map.memory_count === 0 ? (
            <div className="gate">
              <h2>No memories yet</h2>
              <p className="muted">Ingest memories, then reload this map.</p>
            </div>
          ) : (
            <MapCanvas blobs={blobs} highlight={highlight} edges={edges} onPick={pick} />
          )}
          {map?.truncated && (
            <div className="notice">Showing the newest 2,000 memories.</div>
          )}
        </section>
        <aside className="panel">
          <SidePanel
            focus={focus}
            detail={detail}
            neighbors={neighbors}
            onPick={pick}
            onClose={() => {
              setFocus(null);
              setLevel('domains');
            }}
          />
        </aside>
      </div>
    </div>
  );
}

function SidePanel({
  focus,
  detail,
  neighbors,
  onPick,
  onClose,
}: {
  focus: Selection | null;
  detail: MemoryDetail | null;
  neighbors: NeighborPayload | null;
  onPick: (id: string) => void;
  onClose: () => void;
}) {
  if (!focus) {
    return <p className="muted">Pick a domain, type, or memory.</p>;
  }
  return (
    <div>
      <p className="crumb">{crumb(focus)}</p>
      <button className="ghost" type="button" onClick={onClose}>
        Close
      </button>
      {focus.kind === 'domain' && (
        <>
          <h2>{focus.domain.label}</h2>
          <p>{focus.domain.summary}</p>
          <ul className="list">
            {focus.domain.subdomains.map((item) => (
              <li key={item.id}>
                <button type="button" onClick={() => onPick(item.id)}>
                  {item.label} · {item.memory_count}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {focus.kind === 'subdomain' && (
        <>
          <h2>{focus.subdomain.label}</h2>
          <p>{focus.subdomain.summary}</p>
          <ul className="list">
            {focus.subdomain.types.map((item) => (
              <li key={item.id}>
                <button type="button" onClick={() => onPick(item.id)}>
                  {item.label} · {item.memory_count}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {focus.kind === 'type' && (
        <>
          <h2>{focus.type.label}</h2>
          <p>{focus.type.summary}</p>
          <ul className="list">
            {focus.type.memories.map((item) => (
              <li key={item.id}>
                <button type="button" onClick={() => onPick(item.id)}>
                  {item.title}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {focus.kind === 'memory' && (
        <>
          <h2>{detail?.title || focus.memory.title}</h2>
          <p className="muted">
            {detail?.primary_type || focus.memory.primary_type} ·{' '}
            {detail?.taxonomy || focus.memory.taxonomy}
          </p>
          <p>{detail?.content}</p>
          <p className="muted">
            {(detail?.ontology_concepts || focus.memory.ontology_concepts).join(', ') ||
              'No concept tags'}
          </p>
          <h3>Neighbors</h3>
          <ul className="list">
            {(neighbors?.neighbors || []).map((item) => (
              <li key={item.id}>
                <button type="button" onClick={() => onPick(item.id)}>
                  {item.title}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function crumb(focus: Selection): string {
  if (focus.kind === 'domain') {
    return focus.domain.label;
  }
  if (focus.kind === 'subdomain') {
    return `${focus.domain.label} / ${focus.subdomain.label}`;
  }
  if (focus.kind === 'type') {
    return `${focus.domain.label} / ${focus.subdomain.label} / ${focus.type.label}`;
  }
  return `${focus.domain.label} / ${focus.subdomain.label} / ${focus.type.label}`;
}
