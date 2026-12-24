const KEY_NAME = 'dapp.face.apiKey';

export function readApiKey(): string {
  return sessionStorage.getItem(KEY_NAME) || '';
}

export function writeApiKey(value: string): void {
  sessionStorage.setItem(KEY_NAME, value.trim());
}

export function clearApiKey(): void {
  sessionStorage.removeItem(KEY_NAME);
}

async function apiGet<T>(path: string, key: string): Promise<T> {
  const response = await fetch(path, {
    headers: {'X-API-Key': key},
  });
  if (response.status === 401) {
    throw new Error('Invalid or missing API key');
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as {detail?: string};
      if (body.detail) {
        detail = body.detail;
      }
    } catch {
      /* keep status text */
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export function fetchMap(key: string, taxonomy?: string) {
  const params = taxonomy ? `?taxonomy=${encodeURIComponent(taxonomy)}` : '';
  return apiGet<import('./types').KnowledgeMap>(`/memory/knowledge-map${params}`, key);
}

export function fetchMemory(key: string, id: string) {
  return apiGet<import('./types').MemoryDetail>(`/memory/${id}`, key);
}

export function fetchNeighbors(key: string, id: string) {
  return apiGet<import('./types').NeighborPayload>(`/memory/${id}/neighbors`, key);
}

export function searchMemories(key: string, query: string, taxonomy?: string) {
  const params = new URLSearchParams({query, limit: '12'});
  if (taxonomy) {
    params.set('taxonomy', taxonomy);
  }
  return apiGet<{results: import('./types').MemoryPreview[]}>(
    `/memory/search?${params.toString()}`,
    key,
  );
}
