import { useState } from "react";
import { KmzUpload } from "@/components/KmzUpload";
import { Dialog } from "@/components/upload-parts";
import { elementCounts, formatDateTime } from "@/lib/format";
import { useMapGroups } from "@/lib/useKmzEdit";
import type { FixedTarget } from "@/lib/useKmzUpload";

// "KMZ elements" of an edit box: the KMZ folders attached to this segment or site, with the file each came from.
export function MapElements({ owner, onError }: { owner: FixedTarget; onError: (message: string | null) => void }) {
  const { groups, reload } = useMapGroups(owner, onError);
  const [adding, setAdding] = useState(false);
  const closeAdd = () => {
    setAdding(false);
    reload();
  };
  return (
    <section className="mt-4 border-t pt-3 text-body" aria-labelledby={`map-elements-${owner.kind}`}>
      <div className="flex items-center justify-between">
        <h3 id={`map-elements-${owner.kind}`} className="font-semibold">KMZ elements</h3>
        <button type="button" className="btn" onClick={() => setAdding(true)}>Upload KMZ</button>
      </div>
      {groups && groups.length === 0 && <p className="mt-2">None</p>}
      {groups && groups.length > 0 && (
        <ul className="mt-1">
          {groups.map((group) => (
            <li key={group.id} className="border-b border-rule py-2 last:border-b-0" data-testid={`map-group-${group.name}`}>
              <p className="font-semibold">{group.name}</p>
              <p>{elementCounts(group.counts)} · {group.upload.filename}, {formatDateTime(group.upload.created_at)}</p>
            </li>
          ))}
        </ul>
      )}
      {adding && (
        <Dialog title={`Upload KMZ to ${owner.name}`} onClose={closeAdd} cls="m-auto w-[1100px] max-w-[95vw]">
          <div className="mt-4">
            <KmzUpload fixed={owner} />
          </div>
          <div className="mt-4 flex justify-end">
            <button type="button" className="btn" onClick={closeAdd}>Close</button>
          </div>
        </Dialog>
      )}
    </section>
  );
}
