# Set up channelcrew-insights

You need **Python 3.10 or newer**. Nothing else has to be installed first.

| System | Status |
|---|---|
| Linux | Tested by hand and automatically |
| Windows | Automatic tests only; nobody has walked through these steps by hand yet |
| macOS | Not tested |

## Linux and macOS

    python3 -m venv ~/channelcrew/venv
    ~/channelcrew/venv/bin/pip install https://github.com/channelcrew/channelcrew-core/archive/refs/heads/main.zip https://github.com/channelcrew/channelcrew-insights/archive/refs/heads/main.zip
    ~/channelcrew/venv/bin/channelcrew init

On Ubuntu or Debian, if the first line fails: `sudo apt install python3-venv`.

## Windows (PowerShell)

Install Python from https://www.python.org/downloads/ first. Then:

    py -m venv "$HOME\channelcrew\venv"
    & "$HOME\channelcrew\venv\Scripts\pip.exe" install https://github.com/channelcrew/channelcrew-core/archive/refs/heads/main.zip https://github.com/channelcrew/channelcrew-insights/archive/refs/heads/main.zip
    & "$HOME\channelcrew\venv\Scripts\channelcrew.exe" init

## Keys

YouTube needs none. For Instagram numbers, connect your account once with
[this guide](https://github.com/channelcrew/channelcrew-core/blob/main/docs/keys/instagram.md).

## Shorter commands

The guides write `channelcrew-insights ...` without the folder. For that to work, switch the environment on
once in each new terminal:

- Linux and macOS: `source ~/channelcrew/venv/bin/activate`
- Windows: `& "$HOME\channelcrew\venv\Scripts\Activate.ps1"`

If Windows refuses to run that script, keep using the full path instead.

## Update

Run the `pip install` line again with `--upgrade --force-reinstall` after `install`.

## Remove

Delete the `venv` folder. Your settings, keys and numbers stay in the `channelcrew` folder until you
delete that too.
