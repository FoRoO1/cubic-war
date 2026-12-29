# Cubic War desktop build (Windows, Steam)

## Try it
1. Start Steam and sign in.
2. Unzip the Windows build and run CubicWar.exe. F11 toggles full screen.

It ships with App ID 480, Valve's public test app, so Steam will say you are playing "Spacewar".
Parties: one player creates, the others join with the 4-letter code. This needs two computers and
two Steam accounts. It has not been tested against real Steam yet. With App ID 480 the lobby
search is shared with every other test game, so a code may not be found; use your own App ID.
Lobby search can also miss players who are far apart.

## Before you publish
1. Check that nobody else holds the name Cubic War (Steam search and trademark registers).
2. Register at https://partner.steamgames.com/steamdirect and pay the 100 USD fee per game
   (recoupable after 1,000 USD adjusted gross revenue). Identity, bank and tax details are required.
3. Put your App ID in appid.txt, then rebuild:  npm install  &&  npm run build:win
4. In steam/app_build.vdf set your App ID and Depot ID, then upload with SteamCMD from the
   Steamworks SDK:  steamcmd +login <account> +run_app_build <full path>\steam\app_build.vdf +quit
5. In Steamworks, set the launch option to CubicWar.exe (Windows).
6. To make it free, set the game as Free to Play in Steamworks (the 100 USD fee still applies).
   Make the store page: description, screenshots, capsule images, trailer, price, age survey.
7. In the Content Survey, disclose generative AI. This game's code, shapes and text were made
   with an AI (Claude), and players see the result.
8. Timing: 30 days minimum between paying the fee and release, the "coming soon" page must be up
   for at least two weeks, and reviews take a few business days.

## Differences from the web version
- Scores are stored on the player's computer. There is no worldwide leaderboard: that needs
  Steam Leaderboards, which the steamworks.js library used here does not provide.
- No controller support and no achievements yet.

## Free web version
node make-game.js also writes web/index.html. Upload that single file to any static host
(itch.io, Netlify, GitHub Pages). Parties use PeerJS's free public server; some strict networks block it.
Scores are stored in each player's browser.

## Editing the game
game/source.html is the game. make-game.js turns it into game/index.html.
npm start runs it, npm run build:win builds the Windows folder.

Third-party licences: game/three-LICENSE.txt, game/font-LICENSE.txt, and the licence files
Electron places next to the exe. steamworks.js is MIT.
