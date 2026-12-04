import { useState, type InputHTMLAttributes } from "react";

type NumberInputProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "type" | "value" | "onChange"
> & {
  value: number;
  onValueChange: (value: number) => void;
};

/** "05" -> "5", "007.5" -> "7.5"; "0", "0.5" and "" are left as they are. */
function stripLeadingZeros(text: string): string {
  return text.replace(/^(-?)0+(?=\d)/, "$1");
}

/**
 * Number field that keeps what the user types as text, so it can be empty
 * while editing and never shows a leading zero ("05"). An empty field is
 * reported as 0 and shows "0" again when the user leaves it.
 */
export default function NumberInput({
  value,
  onValueChange,
  onBlur,
  ...inputProps
}: NumberInputProps) {
  const [text, setText] = useState(String(value));
  const [previousValue, setPreviousValue] = useState(value);

  // The value was changed from outside (e.g. a Reset button): show it.
  if (value !== previousValue) {
    setPreviousValue(value);
    if (Number(text) !== value) {
      setText(String(value));
    }
  }

  return (
    <input
      {...inputProps}
      type="number"
      value={text}
      onChange={(event) => {
        const cleaned = stripLeadingZeros(event.target.value);
        setText(cleaned);
        onValueChange(cleaned === "" ? 0 : Number(cleaned));
      }}
      onBlur={(event) => {
        if (text === "") {
          setText("0");
        }
        onBlur?.(event);
      }}
    />
  );
}
