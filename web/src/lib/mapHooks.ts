import { useEffect, useLayoutEffect, useState } from "react";
import { api } from "@/api/client";
import { fitView, MALAYSIA, type Camera, type Size } from "@/lib/mapGeometry";
import type { MapData, SegmentFeature, SiteFeature } from "@/lib/mapLayers";

export function useMapData(version: number) {
  const [segments, setSegments] = useState<MapData<SegmentFeature> | null>(null);
  const [sites, setSites] = useState<MapData<SiteFeature> | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    Promise.all([api.get("/api/map/segments"), api.get("/api/map/sites")])
      .then(([loadedSegments, loadedSites]) => {
        if (live) {
          setSegments(loadedSegments as unknown as MapData<SegmentFeature>);
          setSites(loadedSites as unknown as MapData<SiteFeature>);
        }
      })
      .catch(() => {
        if (live) {
          setFailed(true);
        }
      });
    return () => {
      live = false;
    };
  }, [version]);
  return { segments, sites, failed };
}

// Map size from the card; the camera starts on Malaysia (the data fit follows once segments arrive).
export type CameraUpdate = (current: Camera | null) => Camera | null;

// The box exists only while the Map sub-tab shows, so observe it when `enabled` and skip it otherwise.
export function useMapSize(box: React.RefObject<HTMLDivElement | null>, setCamera: (update: CameraUpdate) => void, enabled: boolean) {
  const [size, setSize] = useState<Size>({ w: 0, h: 0 });
  useLayoutEffect(() => {
    const element = box.current;
    if (!enabled || !element) {
      return;
    }
    const observer = new ResizeObserver(() => {
      setSize({ w: element.clientWidth, h: element.clientHeight });
      setCamera((current) => {
        if (current || !element.clientWidth) {
          return current;
        }
        return fitView(MALAYSIA, element.clientWidth, element.clientHeight, 8);
      });
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, [box, setCamera, enabled]);
  return size;
}
