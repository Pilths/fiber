import { useEffect, useLayoutEffect, useState } from "react";
import { api } from "@/api/client";
import { fitView, MALAYSIA, type Camera, type Size } from "@/lib/mapGeometry";
import type { KmzElements } from "@/lib/kmzLayers";
import type { MapData, SegmentFeature, SiteFeature } from "@/lib/mapLayers";
import { ignoreFailure } from "@/lib/utils";

export function useFullscreen(box: React.RefObject<HTMLDivElement | null>) {
  const [full, setFull] = useState(false);
  useEffect(() => {
    const onChange = () => setFull(document.fullscreenElement === box.current);
    document.addEventListener("fullscreenchange", onChange);
    return () => document.removeEventListener("fullscreenchange", onChange);
  }, [box]);
  const toggleFull = () => {
    const request = full ? document.exitFullscreen() : box.current!.requestFullscreen();
    request.catch(ignoreFailure);
  };
  return { full, toggleFull };
}

export function useMapData(version: number) {
  const [segments, setSegments] = useState<MapData<SegmentFeature> | null>(null);
  const [sites, setSites] = useState<MapData<SiteFeature> | null>(null);
  const [kmz, setKmz] = useState<KmzElements | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    // KMZ elements are extra: if they fail to load, the map still shows segments and sites
    const kmzRequest = api.get("/api/map/kmz-elements").catch(() => null);
    Promise.all([api.get("/api/map/segments"), api.get("/api/map/sites"), kmzRequest])
      .then(([loadedSegments, loadedSites, loadedKmz]) => {
        if (live) {
          setSegments(loadedSegments as unknown as MapData<SegmentFeature>);
          setSites(loadedSites as unknown as MapData<SiteFeature>);
          setKmz(loadedKmz as unknown as KmzElements | null);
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
  return { segments, sites, kmz, failed };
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
