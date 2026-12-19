# 0270. Draw panel digits without leading zeros

Provisional, chosen unattended on 19 December 2026.

A [panel](0155-screen-artwork.md) bound with `digits` always drew every
cell, so a health of 7 read `007`. Two authors baked strips of a hundred
numbers and used `frame` instead. The [panel reader](../../crates/store/src/panel.rs)
now takes one optional word after the count.

```text
810.digits speed 3
811.digits health 3 right
```

Without the word nothing changes. The record, the quads and the picture
of an existing world are the same as before. With `right` the value is
rounded and clamped as before and each digit keeps the cell it has in the
padded form. Cells left of the first nonzero digit are not drawn. Zero
draws one `0` in the last cell. The number is therefore right aligned in
the panel and its units digit never moves. `show`, `opacity` and
[`offset`](0258-panel-offset.md) apply to each remaining digit as before.
The word is written back by the store, can be fixed by the director with
the rest of `digits`, and is refused on `frame` and `fill`. Any other
third word is refused. Panels are outside the kernel, so state hashes do
not change.

## Rejected

- **Left or centred digits.** Left needs the digits to move by whole
  cells as the number grows. Centred needs half cells for an even gap
  and a rule for which side takes the odd pixel. Neither was asked for
  by a test. The alignment word leaves room for `left` and `centre`
  later without changing the meaning of `right`.
- **A separate field such as `810.trim`.** It would let `frame` and
  `fill` panels carry a meaningless setting and adds a second record to
  fix and diff for one display choice.
- **Making trimming the default.** Existing worlds must draw the same
  picture.
- **A blank tile in the atlas for empty cells.** It would require an
  eleventh crop in every existing strip.

## Checks

```sh
cargo test --release --locked -p store --test textures -- panels
cargo test --release --locked -p render --test panels -- --nocapture
```

`right_aligned_digits_drop_leading_zeros_and_keep_their_cells` compares
18 with the last two cells of the padded panel, checks 0, −3, 7, 9.5,
100 and an overflow, a missing value, the round trip, equal scenes and
state hashes, and five malformed records.
