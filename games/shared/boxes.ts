// Shared by the games: questions about boxes, answered from their shapes.
// Nothing here knows a game.

/** Is the point over or in the box, looking down (y is not compared)? */
function over(point: Vec3, box: Body): boolean {
  if (box.shape.kind !== "box") return false;
  const size = box.shape.size;
  return (
    Math.abs(point.x - box.position.x) <= size.x / 2 &&
    Math.abs(point.z - box.position.z) <= size.z / 2
  );
}

/** The height of the top of a box that has not been turned. */
function topOf(box: Body): number {
  return box.shape.kind === "box" ? box.position.y + box.shape.size.y / 2 : box.position.y;
}
