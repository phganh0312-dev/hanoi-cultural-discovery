// Decorative map art is intentionally separate from database place markers.
// Coordinates are illustrative and never represent searchable locations.
export const mapDecorationGroups = [
  {
    id: "heritage",
    items: [
      { id: "co-loa", art: "village-gate", position: [21.18, 105.63], size: "large", tilt: -2 },
      { id: "van-mieu", art: "van-mieu", position: [21.015, 105.835], size: "large", tilt: 1 },
      { id: "turtle-tower", art: "turtle-tower", position: [21.00, 105.91], size: "small", tilt: -3 },
      { id: "long-bien", art: "long-bien-bridge", position: [21.14, 105.85], size: "large", tilt: 2 },
      { id: "old-quarter", art: "old-house", position: [20.90, 105.80], size: "medium", tilt: -2 },
      { id: "imperial-city", art: "imperial-gate", position: [21.20, 105.75], size: "large", tilt: 2 },
      { id: "village-hall-west", art: "village-hall", position: [20.89, 105.61], size: "medium", tilt: -2 },
      { id: "pagoda-northeast", art: "pagoda", position: [20.82, 105.91], size: "small", tilt: 2 },
      { id: "puppet-theatre", art: "water-puppets", position: [20.88, 105.91], size: "medium", tilt: -1 },
    ],
  },
  {
    id: "craft-villages",
    items: [
      { id: "bat-trang", art: "bat-trang-pottery", position: [21.02, 105.99], size: "medium", tilt: 2 },
      { id: "van-phuc", art: "silk-loom", position: [20.77, 105.72], size: "medium", tilt: -2 },
      { id: "folk-art", art: "folk-painting", position: [21.10, 105.72], size: "medium", tilt: 2 },
      { id: "to-he", art: "to-he", position: [20.82, 105.82], size: "medium", tilt: -2 },
      { id: "do-paper", art: "do-paper", position: [21.30, 105.76], size: "small", tilt: 3 },
      { id: "lacquer", art: "lacquerware", position: [20.69, 105.69], size: "medium", tilt: -1 },
    ],
  },
  {
    id: "everyday-hanoi",
    items: [
      { id: "old-tree-northwest", art: "old-tree", position: [21.26, 105.43], size: "medium", tilt: -2 },
      { id: "pond-southwest", art: "lotus-pond", position: [20.65, 105.79], size: "medium", tilt: 1 },
      { id: "park-bench", art: "park-bench", position: [20.72, 105.91], size: "small", tilt: -2 },
      { id: "bicycle", art: "bicycle", position: [21.08, 105.91], size: "small", tilt: 2 },
      { id: "tea-stall", art: "tea-stall", position: [20.99, 105.65], size: "medium", tilt: -2 },
      { id: "bookshop", art: "bookshop", position: [21.31, 105.84], size: "small", tilt: 1 },
      { id: "lanterns", art: "lanterns", position: [20.83, 105.73], size: "small", tilt: 2 },
      { id: "flower-garden", art: "flower-garden", position: [20.68, 105.96], size: "small", tilt: -2 },
      { id: "shade-tree-west", art: "old-tree", position: [21.005, 105.395], size: "medium", tilt: 2 },
      { id: "little-garden-south", art: "flower-garden", position: [20.65, 105.885], size: "small", tilt: 1 },
    ],
  },
];

export const stickerDimensions = {
  large: [64, 66],
  medium: [48, 50],
  small: [34, 36],
};
