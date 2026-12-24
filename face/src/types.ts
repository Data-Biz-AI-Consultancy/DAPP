export type Level = 'domains' | 'subdomains' | 'types' | 'memories';

export type MemoryPreview = {
  id: string;
  title: string;
  category?: string | null;
  taxonomy?: string | null;
  ontology_concepts: string[];
  primary_type: string;
  x?: number;
  y?: number;
  content?: string | null;
  score?: number;
};

export type TypeNode = {
  id: string;
  label: string;
  summary: string;
  memory_count: number;
  x: number;
  y: number;
  r: number;
  memories: MemoryPreview[];
  preview: string[];
};

export type SubdomainNode = {
  id: string;
  label: string;
  summary: string;
  memory_count: number;
  x: number;
  y: number;
  r: number;
  types: TypeNode[];
};

export type DomainNode = {
  id: string;
  label: string;
  summary: string;
  memory_count: number;
  x: number;
  y: number;
  r: number;
  subdomains: SubdomainNode[];
};

export type KnowledgeMap = {
  status: string;
  instance_id: string;
  memory_count: number;
  shown_count: number;
  truncated: boolean;
  taxonomy?: string | null;
  domains: DomainNode[];
};

export type MemoryDetail = {
  id: string;
  title: string;
  content?: string | null;
  category?: string | null;
  taxonomy?: string | null;
  ontology_concepts: string[];
  metadata: Record<string, unknown>;
  primary_type: string;
};

export type NeighborPayload = {
  id: string;
  neighbors: MemoryPreview[];
  shared_concepts: MemoryPreview[];
};

export type Selection =
  | {kind: 'domain'; domain: DomainNode}
  | {kind: 'subdomain'; domain: DomainNode; subdomain: SubdomainNode}
  | {kind: 'type'; domain: DomainNode; subdomain: SubdomainNode; type: TypeNode}
  | {
      kind: 'memory';
      domain: DomainNode;
      subdomain: SubdomainNode;
      type: TypeNode;
      memory: MemoryPreview;
    };
