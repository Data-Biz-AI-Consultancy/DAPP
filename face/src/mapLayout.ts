import type {
  DomainNode,
  Level,
  MemoryPreview,
  Selection,
  SubdomainNode,
} from './types';

export const PALETTE = [
  '#d7c4a3',
  '#9bb7a5',
  '#c9a0a0',
  '#a3b4d7',
  '#d7c07a',
  '#b7a3d7',
  '#a3d7cf',
  '#d7b08a',
];

export type Blob = {
  id: string;
  label: string;
  x: number;
  y: number;
  r: number;
  color: string;
  count?: number;
};

export function blobsFor(
  domains: DomainNode[],
  level: Level,
  focus: Selection | null,
): Blob[] {
  if (level === 'domains') {
    return domains.map((domain, index) => ({
      id: domain.id,
      label: domain.label,
      x: domain.x,
      y: domain.y,
      r: domain.r,
      color: PALETTE[index % PALETTE.length],
      count: domain.memory_count,
    }));
  }
  const scopedDomains = focus ? [domainOf(focus)] : domains;
  if (level === 'subdomains') {
    return scopedDomains.flatMap((domain, domainIndex) =>
      domain.subdomains.map((sub, index) => ({
        id: sub.id,
        label: sub.label,
        x: sub.x,
        y: sub.y,
        r: sub.r,
        color: PALETTE[(domainIndex + index) % PALETTE.length],
        count: sub.memory_count,
      })),
    );
  }
  const scopedSubs = focusSubdomains(scopedDomains, focus);
  if (level === 'types') {
    return scopedSubs.flatMap((sub, subIndex) =>
      sub.types.map((type, index) => ({
        id: type.id,
        label: type.label,
        x: type.x,
        y: type.y,
        r: type.r,
        color: PALETTE[(subIndex + index) % PALETTE.length],
        count: type.memory_count,
      })),
    );
  }
  return scopedSubs.flatMap((sub) =>
    sub.types.flatMap((type, typeIndex) =>
      type.memories.map((memory, index) => ({
        id: memory.id,
        label: memory.title,
        x: memory.x ?? type.x,
        y: memory.y ?? type.y,
        r: 0.045,
        color: PALETTE[(typeIndex + index) % PALETTE.length],
      })),
    ),
  );
}

export function findSelection(
  domains: DomainNode[],
  id: string,
): Selection | null {
  for (const domain of domains) {
    if (domain.id === id) {
      return {kind: 'domain', domain};
    }
    for (const subdomain of domain.subdomains) {
      if (subdomain.id === id) {
        return {kind: 'subdomain', domain, subdomain};
      }
      for (const type of subdomain.types) {
        if (type.id === id) {
          return {kind: 'type', domain, subdomain, type};
        }
        const memory = type.memories.find((item) => item.id === id);
        if (memory) {
          return {kind: 'memory', domain, subdomain, type, memory};
        }
      }
    }
  }
  return null;
}

export function allMemories(domains: DomainNode[]): MemoryPreview[] {
  return domains.flatMap((domain) =>
    domain.subdomains.flatMap((sub) =>
      sub.types.flatMap((type) => type.memories),
    ),
  );
}

function domainOf(focus: Selection): DomainNode {
  return focus.domain;
}

function focusSubdomains(
  domains: DomainNode[],
  focus: Selection | null,
): SubdomainNode[] {
  if (!focus) {
    return domains.flatMap((domain) => domain.subdomains);
  }
  if (focus.kind === 'domain') {
    return focus.domain.subdomains;
  }
  if (focus.kind === 'subdomain') {
    return [focus.subdomain];
  }
  return [focus.subdomain];
}

export function nextLevel(level: Level): Level {
  if (level === 'domains') {
    return 'subdomains';
  }
  if (level === 'subdomains') {
    return 'types';
  }
  return 'memories';
}
