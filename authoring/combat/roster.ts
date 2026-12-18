// Copy a move set and its body references without sharing collision volumes.
// An author's move IDs, timings, group and damage values stay as written.
function combatInstance(actor: CombatActor, id: number, spawn: Vec3, yaw: number,
                        slots: number): CombatActor {
    if (!Number.isSafeInteger(id) || id < 1 || !Number.isSafeInteger(slots) ||
        slots < 1 || !Number.isSafeInteger(id+slots-1)) throw Error("Invalid fighter ID span")
    const remap = <T extends CombatVolume>(part: T): T => {
        const offset = part.body - actor.id
        if (!Number.isSafeInteger(offset) || offset < 0 || offset >= slots)
            throw Error("Unmapped fighter body " + part.body)
        return {...part, body: id + offset}
    }
    const moves = actor.moves.map(move => move.kind === "strike" ?
        {...move, edges:move.edges.map(remap)} : move)
    const guard = actor.guard && {...actor.guard, surfaces:actor.guard.surfaces?.map(remap)}
    const next = {...actor,id,spawn,yaw,guard,moves,hurt:actor.hurt.map(remap)}
    combatValidate(next)
    return next
}
