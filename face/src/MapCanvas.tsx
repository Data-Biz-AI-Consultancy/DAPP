import type {Blob} from './mapLayout';

type Props = {
  blobs: Blob[];
  highlight: Set<string>;
  edges: {from: string; to: string}[];
  onPick: (id: string) => void;
};

function project(value: number, size: number): number {
  return ((value + 1.2) / 2.4) * size;
}

export default function MapCanvas({blobs, highlight, edges, onPick}: Props) {
  const size = 900;
  const byId = new Map(blobs.map((blob) => [blob.id, blob]));
  return (
    <svg viewBox={`0 0 ${size} ${size}`} width="100%" height="100%" role="img">
      {edges.map((edge) => {
        const from = byId.get(edge.from);
        const to = byId.get(edge.to);
        if (!from || !to) {
          return null;
        }
        return (
          <line
            key={`${edge.from}-${edge.to}`}
            x1={project(from.x, size)}
            y1={project(from.y, size)}
            x2={project(to.x, size)}
            y2={project(to.y, size)}
            stroke="#f5f5f5"
            strokeOpacity={0.45}
            strokeWidth={2}
          />
        );
      })}
      {blobs.map((blob) => {
        const cx = project(blob.x, size);
        const cy = project(blob.y, size);
        const radius = Math.max(18, blob.r * size * 0.42);
        const active = highlight.size === 0 || highlight.has(blob.id);
        return (
          <g
            key={blob.id}
            className="blob"
            role="button"
            tabIndex={0}
            aria-label={blob.label}
            onClick={() => onPick(blob.id)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                onPick(blob.id);
              }
            }}
            opacity={active ? 1 : 0.25}
          >
            <ellipse
              cx={cx}
              cy={cy}
              rx={radius * 1.15}
              ry={radius}
              fill={blob.color}
              fillOpacity={0.55}
              stroke="#f5f5f5"
              strokeWidth={highlight.has(blob.id) ? 4 : 2}
            />
            <text x={cx} y={cy} textAnchor="middle" dominantBaseline="middle">
              {blob.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
