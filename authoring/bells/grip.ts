// Defer letting go by one sample. A brief loss of contact between
// two held samples should not commit the crew to lowering the load.
function letGo(p: Player): boolean {
  return !p.held("grab") && !p.released("grab");
}
