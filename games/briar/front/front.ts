// Titles 1–8 announce a location. 9 and 10 end the story, 11 marks death,
// and 12 opens the game. Captions and custom prompts use the IDs supplied
// to front.build. An omitted or zero ID clears the corresponding panel.
interface BriarFront {
    // Grafts collected, spent, then spent on reach. Unspent grafts keep their sprig.
    grafts?: number
    ink?: number
    reach?: number
    charges?: number
    title?: number
    titleAlpha?: number
    caption?: number
    captionAlpha?: number
    prompt?: number
    action?: number
    pad?: boolean
    veil?: number
}

// Actions are 1 interact, 2 parry, 3 heal, 4 skip, 5 retry, 6 reach,
// 7 healing, 8 choose a binding, 9 choose the ending. Positive prompts replace a label.
// A prompt on its own uses the interaction key.
function briarFront(w: World, opts: BriarFront = {}): void {
    const grafts = Math.max(0, Math.min(2, Math.floor(opts.grafts ?? 0)))
    const ink = Math.max(0, Math.min(grafts, Math.floor(opts.ink ?? grafts)))
    const reach = Math.max(0, Math.min(ink, Math.floor(opts.reach ?? 0)))
    const healing = ink - reach
    const charges = Math.max(0, Math.min(healing + 3, Math.floor(opts.charges ?? 0)))
    const pad = opts.pad ? 1 : 0
    const prompt = Math.floor(opts.prompt ?? 0)
    const action = Math.floor(opts.action ?? (prompt > 0 ? 1 : 0))
    const button = action >= 1 && action <= 7
    const index = action === 5 ? 3 : action > 5 ? action - 2 : action - 1
    w.set("ink_graft_a", reach > 0 ? 1 : ink > 0 ? 2 : grafts > 0 ? 3 : 0)
    w.set("ink_graft_b", reach > 1 ? 1 : ink > 1 ? 2 : grafts > 1 ? 3 : 0)
    w.set("ink_charges", charges + (healing === 2 ? 9 : healing === 1 ? 4 : 0))
    w.set("ink_veil", opts.veil ?? 0)
    w.set("ink_title", opts.title ?? 0)
    w.set("ink_bloom", opts.titleAlpha ?? 1)
    w.set("ink_line", opts.caption ?? 0)
    w.set("ink_voice", opts.captionAlpha ?? 1)
    w.set("ink_hint", button ? (prompt > 0 ? prompt : -action) : 0)
    w.set("ink_key", button ? index * 2 + pad : 0)
    // Keep the longer Enter and Start caps centred with their labels.
    w.set("ink_cap", index === 3 ? -5 : 0)
    w.set("ink_label", index === 3 ? 5 : 0)
    w.set("ink_pair", action === 8 ? 1 : action === 9 ? 2 : 0)
    w.set("ink_pad", pad)
}
