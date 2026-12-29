# Third-party notices

Vega Mark 9 itself is MIT-licensed (see `LICENSE`). It uses or connects to the following. Licences are quoted from the projects' own published terms; check the linked sources for the current text.

## Software used by Vega

| Component | How it is used | Licence |
|---|---|---|
| [build123d](https://github.com/gumyr/build123d) | Optional CAD engine, installed by you with `setup_cad` into a local virtual environment. Not bundled. | Apache-2.0 |
| [Leaflet](https://leafletjs.com) | Map views. Loaded at run time from cdnjs, not bundled. | BSD-2-Clause |
| [hls.js](https://github.com/video-dev/hls.js) | Live video streams. Loaded at run time from cdnjs, not bundled. | Apache-2.0 |
| Python standard library | Launcher | PSF licence |

Vega's launcher, interface, orb, CAD viewer and mind-map code were written for this project. The earlier Vega design was inspired by the idea of a voice-driven personal assistant; no code from other assistants is included.

## Data and attribution

Map and data sources require attribution, shown in the relevant views:

- Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Place search uses Nominatim under the [OSMF usage policy](https://operations.osmfoundation.org/policies/nominatim/): light, interactive use only.
- Weather data by [Open-Meteo](https://open-meteo.com) (CC BY 4.0). Open-Meteo's free service is for non-commercial use.
- Radar by [RainViewer](https://www.rainviewer.com).
- Satellite imagery tiles: Esri, Maxar, Earthstar Geographics and the GIS user community (via ArcGIS).
- Earthquake data: U.S. Geological Survey. Natural-event data: NASA EONET.
- Flight routes: [adsbdb](https://www.adsbdb.com).
- Images: [Openverse](https://openverse.org), [Wikimedia Commons](https://commons.wikimedia.org), [Flickr](https://www.flickr.com). Each image keeps its own licence and creator; Vega shows what the provider reports.
- Prices: [CoinGecko](https://www.coingecko.com).
- Camera listings: OSIRIS (`osirisai.live`), a third-party service with no published terms known to this project. Cameras stay the property of their operators.

Names of services and companies are trademarks of their owners and are used only to say which service Vega talks to.
