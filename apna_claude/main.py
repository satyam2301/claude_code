"""Entry point for apna_claude."""

from apna_claude.config import load_config
from apna_claude.llm.factory import get_llm


def run() -> None:
    """Load configuration and run a basic LLM sanity check."""
    config = load_config()
    llm_cfg = config.get("llm", {})
    print(
        f"Loaded config: provider={llm_cfg.get('provider')}, "
        f"model={llm_cfg.get('model')}, "
        f"api_key_set={bool(llm_cfg.get('api_key'))}"
    )

    if not llm_cfg.get("api_key"):
        env_var = llm_cfg.get("api_key_env", "GROQ_API_KEY")
        print(f"Add {env_var} to your .env file to test the LLM call.")
        return

    client = get_llm(config)
    response = client.chat.completions.create(
        model=llm_cfg["model"],
        temperature=llm_cfg.get("temperature", 0.2),
        max_tokens=llm_cfg.get("max_tokens", 4096),
        messages=[{"role": "user", "content": "Calculate 5+10"}],
    )
    print(response.choices[0].message.content)


if __name__ == "__main__":
    run()
