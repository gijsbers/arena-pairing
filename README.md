# Arena Pairing – Chess Tournament Assistant for continuous ad-hoc pairing

**More chess, less waiting.**

Arena is a free, open-source application for organising chess club competitions, casual tournaments and other chess events.

Unlike traditional tournaments with fixed rounds, Arena permits pairing as soon as a suitable opponent is available. There is no need to wait for everyone else to finish. Players can join, take a break or leave at any time.

Arena suggests pairings between players of similar strength, takes previous encounters into account and adapts its suggestions as the tournament progresses. The organiser always remains in full control of the pairing.

## What can Arena do?

- Always propose up to four complete pairings of all ready players.
- Use Elo ratings or a simple club rating scale from 1 to 10.
- Reuse player lists from CSV files or previous Arena tournaments.
- Look up players in a locally downloaded FIDE rating list.
- Record results and display live standings and game history.
- Print pairings, standings and other reports, or save them as PDF files.
- Save tournament progress automatically and resume later.

Arena works offline. No account or internet connection is required during play.

The interface is available in Dutch, English, French, German and Spanish.
It supports adjustable text size, colour themes and screen layouts.

## Getting Arena

Check the [Releases page](https://github.com/gijsbers/arena-pairing/releases/latest) for available downloads.  Windows is fully supported with an installer and the Linux desktop is supported as well.

- [Official website](https://gijsbers.github.io/arena-pairing/)
- [User guide (PDF)](docs/USER-GUIDE.pdf) · [User guide (text)](docs/USER-GUIDE.md)

## Run from source

Use Python 3.13 and a virtual environment. Install `requirements.txt` and run `python main.py`. See [Windows build](WINDOWS-BUILD.md) or [Linux build](LINUX-BUILD.md) to create the packaged distributions, and [source code and licenses](SOURCE-CODE.md) for third-party components.

## Feedback and suggestions

Chess clubs and organisers are welcome to share their experiences, report problems or suggest improvements on the [Issues page](https://github.com/gijsbers/arena-pairing/issues).

## License

Arena is free and open-source software, released under the [GNU General Public License, version 3](LICENSE).
