# Cubic War

A free wave-survival FPS with 18 weapons, 6 maps and co-op for up to 4 players.

**Play in your browser:** https://foroo1.github.io/cubic-war/

Text chat: press T or Enter. Voice chat: join it in a party, then hold V to talk.

**Download:**

- [CubicWar-web.zip](https://github.com/FoRoO1/cubic-war/raw/main/CubicWar-web.zip): unzip (keep both files together) and open `index.html` in Chrome, Edge or Firefox. Needs an internet connection. Parties work.
- Windows app, on the [releases page](https://github.com/FoRoO1/cubic-war/releases): unzip `CubicWar-windows.zip` and run `CubicWar.exe`. Solo play; parties in this build need Steam running.

## Source code

- `index.html` and `kit.js`: the game as played online.
- `source/desktop/`: Windows and Steam project. Run `npm install`, then `npm run build:win`.
- `source/unreal-kit/`: the original models, game data and Unreal Engine builder script.
- `source/kit-converter/pack.py`: turns the kit into `kit.js` (`python3 pack.py ../unreal-kit kit.js`).
