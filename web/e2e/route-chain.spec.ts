import { expect, test } from "@playwright/test";
import { hopText, orderRoute, routeEnds } from "../src/lib/routeChain";

// Pure function, no browser and no database.
test("segments stored as (B,A) and (B,C) read A to B, then B to C; the ends are A to C", () => {
  const route = orderRoute([{ from: "B", to: "A" }, { from: "B", to: "C" }]);
  expect(route.chain).toBe(true);
  expect(route.hops.map(hopText)).toEqual(["A → B", "B → C"]);
  expect(routeEnds(route)).toBe("A → C");
});

test("the order does not depend on which segment is stored first", () => {
  const route = orderRoute([{ from: "C", to: "B" }, { from: "A", to: "B" }, { from: "D", to: "C" }]);
  expect(route.hops.map(hopText).sort()).toEqual(["A → B", "B → C", "C → D"]);
  expect(routeEnds(route)).toMatch(/^(A → D|D → A)$/);
});

test("one segment stays as stored", () => {
  const route = orderRoute([{ from: "B", to: "A" }]);
  expect(route.hops.map(hopText)).toEqual(["B → A"]);
  expect(routeEnds(route)).toBe("B → A");
});

test("a star is not a chain: stored order and direction are kept", () => {
  const links = [{ from: "B", to: "A" }, { from: "B", to: "C" }, { from: "B", to: "D" }];
  const route = orderRoute(links);
  expect(route.chain).toBe(false);
  expect(route.hops).toEqual(links);
  expect(routeEnds(route)).toBe("B → A");
});

test("a loop is not a chain either", () => {
  const links = [{ from: "A", to: "B" }, { from: "B", to: "C" }, { from: "C", to: "A" }];
  expect(orderRoute(links)).toEqual({ hops: links, chain: false });
});
