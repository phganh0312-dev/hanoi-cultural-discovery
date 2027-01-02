import assert from "node:assert/strict";
import test from "node:test";
import {
  DEMO_CATEGORIES,
  DEMO_EVENT_SCHEDULES,
  DEMO_EVENTS,
  DEMO_PLACES,
  getDemoEventSchedules,
  getDemoPlaceTags,
  getDemoPlaces,
} from "../src/data/demoCatalog.js";

test("demo catalog has mapped places, categories, and no invented photo URLs", () => {
  assert.equal(DEMO_CATEGORIES.length, 5);
  assert.equal(DEMO_PLACES.length, 10);
  assert.ok(DEMO_EVENTS.length > 0);
  assert.ok(DEMO_EVENT_SCHEDULES.length > 0);

  for (const place of DEMO_PLACES) {
    assert.ok(DEMO_CATEGORIES.some((category) => category.Category_id === place.Category_id));
    assert.ok(Number.isFinite(place.Latitude));
    assert.ok(Number.isFinite(place.Longitude));
    assert.equal(place.Image_url, null);
  }
});

test("demo search ignores Vietnamese accents and filters by category, ward, and tag", () => {
  assert.deepEqual(
    getDemoPlaces({ keyword: "van mieu" }).map((place) => place.Place_id),
    ["P0001"],
  );
  assert.ok(getDemoPlaces({ keyword: "den quan thanh" }).some((place) => place.Place_id === "P0030"));
  assert.ok(getDemoPlaces({ categoryId: "C004" }).every((place) => place.Category_id === "C004"));
  assert.deepEqual(
    getDemoPlaces({ ward: "hoan kiem" }).map((place) => place.Place_id),
    ["P0009", "P0033"],
  );
  assert.ok(getDemoPlaces({ tagId: "T0034" }).some((place) => place.Place_id === "P0011"));
});

test("place tags and event schedules are scoped to their selected record", () => {
  assert.ok(getDemoPlaceTags("P0001").some((tag) => tag.Tag_id === "T0001"));
  assert.deepEqual(getDemoPlaceTags("missing"), []);
  assert.deepEqual(
    getDemoEventSchedules("E0001").map((schedule) => schedule.Schedule_id),
    ["ES001", "ES002", "ES003"],
  );
  assert.deepEqual(getDemoEventSchedules("missing"), []);
});
