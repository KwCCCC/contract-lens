import type { components } from "@/api/openapi";

type ClauseMetadata = components["schemas"]["ClauseMetadata"];

export function ClauseMetadataBadges({ metadata }: { metadata: ClauseMetadata }) {
  const items: string[] = [];
  if (metadata.has_table) items.push("표 1개 포함");
  if (metadata.has_stamp) items.push("도장 확인됨");
  if (metadata.has_handwriting) items.push("손글씨 특약 포함");
  if (items.length === 0) return null;
  return (
    <div data-testid="clause-metadata-badges" className="mt-1 flex gap-1.5">
      {items.map((t) => (
        <span
          key={t}
          className="text-[10px] text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded"
        >
          {t}
        </span>
      ))}
    </div>
  );
}
