use super::{PAGE, QUEUE_SLOT, SLOT, fragment};
use rmcp::serde_json::{self, Value, json};

#[test]
fn review_text_cannot_replace_a_slot_or_end_the_script() {
    assert_eq!(PAGE.matches(SLOT).count(), 1);
    assert_eq!(PAGE.matches(QUEUE_SLOT).count(), 1);
    let text = format!("</ScRiPt><script>throw 1</script> {QUEUE_SLOT} {SLOT} \"\\\nŽlutý");
    let queue = vec![json!({"proposal": {"world": text, "options": [{"name": text}]}})];
    for count in [0, 1, 24] {
        let notes: Vec<_> = (0..count)
            .map(|tick| json!({"tick": tick, "text": text.repeat(tick + 1)}))
            .collect();
        let data = json!({"changes":[text], "sides":[{"file":text}], "notes":notes});
        let html = fragment(&data.to_string(), &queue).unwrap();
        let assignment = |name| -> Value {
            let line = html
                .split_once(name)
                .unwrap()
                .1
                .split_once(";\n")
                .unwrap()
                .0;
            assert!(!line.contains('<'));
            serde_json::from_str(line).unwrap()
        };
        assert_eq!(assignment("const DATA = "), data);
        assert_eq!(assignment("const queue = "), json!(queue));
        assert_eq!(html.matches("</script>").count(), 1);
    }
}
