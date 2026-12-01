import { expect, test } from "@playwright/test";
import { selectSegments } from "../src/lib/capacity";
import type { CapacitySegment } from "../src/lib/capacity";

const seg = (id: number, region: string | null, route_type: string, customer_ids: number[]) =>
  ({ segment_id: id, region, route_type, customer_ids }) as unknown as CapacitySegment;
const SEGMENTS = [
  seg(1, "North", "Trunk", [1]),
  seg(2, "North", "Metro", [2]),
  seg(3, "East Coast", "DC-TOC", [1, 2]),
  seg(4, null, "Metro", []),
];
const ids = (pick: { region: string | null; route: string; customer: number | null }) =>
  selectSegments(SEGMENTS, pick).map((segment) => segment.segment_id);

test("selectSegments: none, region, route, both, customer, all three, no match", () => {
  expect(ids({ region: null, route: "", customer: null })).toEqual([1, 2, 3, 4]);
  expect(ids({ region: "North", route: "", customer: null })).toEqual([1, 2]);
  expect(ids({ region: "East Coast", route: "", customer: null })).toEqual([3]);
  expect(ids({ region: null, route: "Metro", customer: null })).toEqual([2, 4]);
  expect(ids({ region: "North", route: "Metro", customer: null })).toEqual([2]);
  expect(ids({ region: null, route: "", customer: 1 })).toEqual([1, 3]);
  expect(ids({ region: "North", route: "", customer: 1 })).toEqual([1]);
  expect(ids({ region: "North", route: "DC-TOC", customer: null })).toEqual([]);
});
