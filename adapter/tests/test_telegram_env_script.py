"""scripts/telegram_env.sh — copies a bot token and a chat id from another .env into the terminal's own, and never shows them.
Run here on made-up values with --no-restart (no docker): what is checked is the guard, the backup and the silence."""
import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "telegram_env.sh"
TOKEN, CHAT = "123456789:" + "Ab_-" * 9, "-1001234567890"        # made up: the shape of a token and of a group chat id


def run(tmp_path, source: str, env: str = "SMT_PROVIDER=signalmesh\nSMT_ENV=production\n", *args):
    src, envf = tmp_path / "other.env", tmp_path / ".env"
    src.write_text(source)
    envf.write_text(env)
    p = subprocess.run(["bash", str(SCRIPT), *args, str(src)], capture_output=True, text=True, env={**os.environ, "SMT_ENV_FILE": str(envf)})
    return p, envf, p.stdout + p.stderr


def test_it_copies_both_values_backs_the_file_up_and_prints_neither(tmp_path):
    p, envf, out = run(tmp_path, f"OTHER=1\nTELEGRAM_TOKEN={TOKEN}\nTELEGRAM_CHAT_ID='{CHAT}'\n", "SMT_PROVIDER=signalmesh\nSMT_ENV=production\n", "--no-restart")
    assert p.returncode == 0, out
    body = envf.read_text().splitlines()
    assert body == ["SMT_PROVIDER=signalmesh", "SMT_ENV=production", f"SMT_TELEGRAM_BOT_TOKEN={TOKEN}", f"SMT_TELEGRAM_CHAT_ID={CHAT}"]   # nothing else moved; quotes dropped
    assert TOKEN not in out and CHAT not in out and "1 line · has the shape of a bot token" in out
    baks = list(tmp_path.glob(".env.bak-telegram-*"))
    assert len(baks) == 1 and baks[0].read_text() == "SMT_PROVIDER=signalmesh\nSMT_ENV=production\n" and oct(baks[0].stat().st_mode)[-3:] == "600"
    assert oct(envf.stat().st_mode)[-3:] == "600"


def test_check_writes_nothing_and_says_the_counts(tmp_path):
    p, envf, out = run(tmp_path, f"TELEGRAM_TOKEN={TOKEN}\nTELEGRAM_CHAT_ID={CHAT}\n", "SMT_ENV=production\n", "--check")
    assert p.returncode == 0 and envf.read_text() == "SMT_ENV=production\n" and not list(tmp_path.glob(".env.bak-*"))
    assert "SMT_TELEGRAM_BOT_TOKEN: absent" in out and "nothing was written" in out and TOKEN not in out and CHAT not in out


def test_it_stops_unless_each_key_stands_exactly_once_with_the_right_shape(tmp_path):
    for source, why in ((f"TELEGRAM_CHAT_ID={CHAT}\n", "TELEGRAM_TOKEN stands 0 times"),
                        (f"TELEGRAM_TOKEN={TOKEN}\nTELEGRAM_TOKEN={TOKEN}\nTELEGRAM_CHAT_ID={CHAT}\n", "TELEGRAM_TOKEN stands 2 times"),
                        (f"TELEGRAM_TOKEN=changeme\nTELEGRAM_CHAT_ID={CHAT}\n", "does not have the shape of a bot token"),
                        (f"TELEGRAM_TOKEN={TOKEN}\nTELEGRAM_CHAT_ID=\n", "does not have the shape of a chat id")):
        p, envf, out = run(tmp_path, source, "SMT_ENV=production\n", "--no-restart")
        assert p.returncode == 1 and why in out and "nothing was changed" in out, out
        assert envf.read_text() == "SMT_ENV=production\n" and not list(tmp_path.glob(".env.bak-*"))      # one bad key = neither is written
        assert TOKEN not in out and CHAT not in out and "changeme" not in out


def test_a_different_value_already_there_is_not_overwritten_without_the_word(tmp_path):
    env = f"SMT_TELEGRAM_BOT_TOKEN=987654321:{'Zz' * 18}\nSMT_TELEGRAM_CHAT_ID={CHAT}\n"
    p, envf, out = run(tmp_path, f"TELEGRAM_TOKEN={TOKEN}\nTELEGRAM_CHAT_ID={CHAT}\n", env, "--no-restart")
    assert p.returncode == 1 and "DIFFERENT" in out and envf.read_text() == env
    p, envf, out = run(tmp_path, f"TELEGRAM_TOKEN={TOKEN}\nTELEGRAM_CHAT_ID={CHAT}\n", env, "--no-restart", "--replace")
    assert p.returncode == 0 and envf.read_text() == f"SMT_TELEGRAM_BOT_TOKEN={TOKEN}\nSMT_TELEGRAM_CHAT_ID={CHAT}\n" and "written: SMT_TELEGRAM_BOT_TOKEN ·" in out


def test_the_same_values_again_write_nothing(tmp_path):
    env = f"SMT_TELEGRAM_BOT_TOKEN={TOKEN}\nSMT_TELEGRAM_CHAT_ID={CHAT}\n"
    p, envf, out = run(tmp_path, f"export TELEGRAM_TOKEN=\"{TOKEN}\"\nTELEGRAM_CHAT_ID={CHAT}  # the group\n", env, "--no-restart")
    assert p.returncode == 0 and "nothing was written" in out and envf.read_text() == env and not list(tmp_path.glob(".env.bak-*"))
