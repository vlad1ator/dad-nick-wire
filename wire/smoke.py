"""ONE tiny live call to prove ANTHROPIC_API_KEY works. Costs a fraction of a cent.

python -m wire.smoke         (needs ANTHROPIC_API_KEY)
Uses claude-haiku-5-5, max_tokens=20.
"""
import os
import sys


def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set")
    import anthropic

    msg = anthropic.Anthropic().messages.create(
        model="claude-haiku-5-5",
        max_tokens=20,
        messages=[{"role": "user", "content": "Reply with exactly: wire ok"}],
    )
    text = "".join(getattr(b, "text", "") for b in msg.content).strip()
    print(f"Smoke test reply: {text!r} (in={msg.usage.input_tokens}, out={msg.usage.output_tokens} tokens)")


if __name__ == "__main__":
    main()
