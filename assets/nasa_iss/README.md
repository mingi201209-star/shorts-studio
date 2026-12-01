# NASA ISS and Earth assets (EP.42)

Courtesy NASA. Used in EP.42 ("What happens when space junk hits the space station?"); the publish kit credits "NASA".

| File | Source | Notes |
|---|---|---|
| iss_b.glb | NASA 3D Resources, "International Space Station (ISS) (B)" (github.com/nasa/NASA-3D-Resources) | the whole station, untextured; materials are assigned by the renderer |
| columbus/columbus.glb, columbus/gen-module-side-c.png | NASA 3D Resources, "International Space Station (ISS) (C) (High Res)" (JSC Visual Communications Lab, 2011) | the Columbus module; its side texture converted from TIFF |
| cupola_open.glb | same set | the Cupola, shutters open |
| solar_cell.png, mli_wrinkles.png | same set (Textures/singlepanel.tif, wrinkles.tif) | converted from TIFF |
| earth_day.jpg, earth_night.jpg, earth_water.png | NASA Blue Marble / Black Marble, via the three-globe example images (npm three-globe 2.31.0) | 4096 x 2048 equirectangular |
| region_viirs_2024-03-10.jpg | NOAA-20 VIIRS Corrected Reflectance (True Color), 2024-03-10, from NASA GIBS (gibs.earthdata.nasa.gov, WMS EPSG:4326), four 4096 x 3744 tiles joined | lat 10-42 N, lon 95-60 W (Cuba, the Bahamas, Florida), about 460 m a pixel; blended in under the station |
| earth_clouds.jpg | NASA-derived cloud map, via the globe.gl example (from turban/webgl-earth) | greyscale, 4096 x 2048 |

The JSC set's README asks for a "NASA" courtesy on media that uses its files. NASA imagery is not copyrighted (NASA media
usage guidelines); NASA's name and logos are not used to imply endorsement.
