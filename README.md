## 2026 CCF Origin Cup · Quantum Computing

[Open-Source Innovation Track](https://qcloud.originqc.com.cn/learning/en/2026ccf) · [Origin Quantum’s official winners list](https://qcloud.originqc.com.cn/learning/en/contest/list/60/contest:winners)

**247,620 combined GitHub stars** across **27 projects** · December 2026

Maintainers merged **54 of my pull requests** and incorporated or credited my work in **7 more**.

### Selected contributions

**[NASA JPL · F Prime](https://github.com/nasa/fprime)** — [Documented when queued parameter updates take effect](https://github.com/nasa/fprime/pull/6661) in the Jet Propulsion Laboratory’s flight software framework.

**[NetCDF Operators (NCO)](https://github.com/nco/nco)** — [Fixed a bug](https://github.com/nco/nco/pull/337) that made **6,743,112 missing values** look valid across 12 fields in a radar file. [Reviewed](https://github.com/nco/nco/pull/337#pullrequestreview-6489640382) by [UC Irvine’s Charlie Zender](https://github.com/czender).

**[statsmodels](https://github.com/statsmodels/statsmodels)** — Maintainers split work from [one of my PRs](https://github.com/statsmodels/statsmodels/pull/10740) across five merges covering [scaled SVD](https://github.com/statsmodels/statsmodels/pull/12261), [survival analysis](https://github.com/statsmodels/statsmodels/pull/12259), [ANOVA](https://github.com/statsmodels/statsmodels/pull/12257), [count models](https://github.com/statsmodels/statsmodels/pull/12256) and [a conditional logit test](https://github.com/statsmodels/statsmodels/pull/12258).

**[NSF Unidata · netCDF-Java](https://github.com/Unidata/netcdf-java)** — [Fixed forecast reference times](https://github.com/Unidata/netcdf-java/pull/1643) for six of nine fields in a GRIB file. All nine now report the correct time. [The full integration suite passed.](https://github.com/Unidata/netcdf-java/pull/1643#issuecomment-8044462462)

**[PyData · Sparse](https://github.com/pydata/sparse)** — [Optimized sparse array operations](https://github.com/pydata/sparse/pull/1031). In my benchmark, `where` with NaN fill ran **5.2× faster** (49.745 ms to 9.519 ms). The project’s maintainers [collaborated with researchers at MIT CSAIL](https://github.com/pydata/sparse/discussions/618).

### More contributions

**Earth & planetary science**<br>
[NASA Planetary Data System](https://github.com/NASA-PDS/transform) · [USGS pywatershed](https://github.com/DOI-USGS/pywatershed) · [OSGeo libgeotiff](https://github.com/OSGeo/libgeotiff) · [NSF Unidata](https://www.unidata.ucar.edu/software/netcdf) · [Pangeo](https://github.com/pangeo-data/xESMF)<br>
Generic Mapping Tools began at [Columbia University’s Lamont-Doherty Earth Observatory](https://docs.generic-mapping-tools.org/4/gmt/html/GMT_Tutorial.html).

<details>
<summary>View all six Earth and planetary science contributions</summary>

- **[USGS · pywatershed](https://github.com/DOI-USGS/pywatershed)** — The maintainers [credited and fixed](https://github.com/DOI-USGS/pywatershed/pull/430) the [nested NumPy case I reported](https://github.com/DOI-USGS/pywatershed/pull/429) for YAML exports.
- **[OSGeo · libgeotiff](https://github.com/OSGeo/libgeotiff)** — [Corrected the EPSG codes](https://github.com/OSGeo/libgeotiff/pull/156) for two Polish coordinate zones and added regression coverage.
- **[NASA Planetary Data System](https://github.com/NASA-PDS/transform)** — [Corrected the CSV filename](https://github.com/NASA-PDS/transform/pull/96) in a Transform conversion example.
- **[Unidata · netCDF Users Guide](https://github.com/Unidata/netcdf)** — [Showed how to set different chunk shapes](https://github.com/Unidata/netcdf/pull/73) for variables that share dimensions in [netCDF](https://www.unidata.ucar.edu/software/netcdf).
- **[Generic Mapping Tools](https://github.com/GenericMappingTools/gmt)** — [Corrected six chi-squared operator entries](https://github.com/GenericMappingTools/gmt/pull/9417) across two manuals for [GMT](https://www.generic-mapping-tools.org/).
- **[Pangeo · xESMF](https://github.com/pangeo-data/xESMF)** — [Explained how interpolation weights determine missing output](https://github.com/pangeo-data/xESMF/pull/504) with a two-cell example.

</details>

**Research & engineering**<br>
The [Vesuvius Challenge](https://scrollprize.org/) builds on work at the [University of Kentucky’s EduceLab](https://cs.engr.uky.edu/news/day-herculaneum-scrolls-began-speaking-again) to read the Herculaneum scrolls without unrolling them.

<details>
<summary>Vesuvius Challenge, CAD Sketcher and Bokeh</summary>

- **[Vesuvius Challenge · villa](https://github.com/ScrollPrize/villa)** — Added [Windows network paths](https://github.com/ScrollPrize/villa/pull/1849) and [validated TIFF labels](https://github.com/ScrollPrize/villa/pull/1987) in software for [reading the Herculaneum scrolls](https://scrollprize.org/).
- **[CAD Sketcher](https://github.com/hlorus/CAD_Sketcher)** — [Added IFC4 export](https://github.com/hlorus/CAD_Sketcher/pull/809) for Blender sketches, preserving arcs, circles and holes.
- **[Bokeh](https://github.com/bokeh/bokeh)** — [Clarified SVG export](https://github.com/bokeh/bokeh/pull/16051) for individual plots and layouts.

</details>

**Systems & developer tools**<br>
[Tarsnap](https://github.com/Tarsnap/tarsnap) was created by [Colin Percival](https://www.tarsnap.com/about.html), who earned his doctorate in Computing at the University of Oxford.

<details>
<summary>Tarsnap, RVM, flow-runtime, pass-js and pREST</summary>

- **[Tarsnap](https://github.com/Tarsnap/tarsnap)** — [Corrected the C signal flag declaration](https://github.com/Tarsnap/tarsnap/pull/860) for SIGQUIT in [Colin Percival’s backup client](https://www.tarsnap.com/about.html).
- **[RVM](https://github.com/rvm/rvm)** — [Co-authored a fix for shell loading under `set -u`](https://github.com/rvm/rvm/pull/5691) and [preserved root entries during PATH cleanup](https://github.com/rvm/rvm/pull/5698).
- **[flow-runtime](https://github.com/gajus/flow-runtime)** — Continued earlier work on [Map parameter validation](https://github.com/gajus/flow-runtime/pull/311) and [async Promise fallthrough](https://github.com/gajus/flow-runtime/pull/313).
- **[pass-js](https://github.com/tinovyatkin/pass-js)** — Added [Apple Wallet poster passes, footer fields and Code 39](https://github.com/tinovyatkin/pass-js/pull/700), shipped in [@walletpass/pass-js](https://www.npmjs.com/package/@walletpass/pass-js) [v7.3.0](https://github.com/tinovyatkin/pass-js/releases/tag/v7.3.0).
- **[pREST](https://github.com/prest/docs)** — [Corrected the mock adapter permissions example](https://github.com/prest/docs/pull/10) for the [PostgreSQL API](https://github.com/prest/prest).

</details>

**Applications & interfaces**<br>
I [fixed a data loss bug](https://github.com/moorcheh-ai/memanto/pull/2079) in Memanto, a [persistent memory system for AI agents](https://arxiv.org/abs/2604.22085).

<details>
<summary>Ant Design, Omi, MarkText, Memanto, Cockatrice and three more projects</summary>

- **[Ant Design](https://github.com/ant-design/ant-design)** — [Added accessibility regression tests](https://github.com/ant-design/ant-design/pull/59503) for the Select component.
- **[Omi](https://github.com/BasedHardware/omi)** — Added [external haptic triggers](https://github.com/BasedHardware/omi/pull/13698) and fixed [OCR language selection](https://github.com/BasedHardware/omi/pull/12888) and [Android navigation layout](https://github.com/BasedHardware/omi/pull/12858).
- **[MarkText](https://github.com/marktext/marktext)** — [Fixed custom CSS reset](https://github.com/marktext/marktext/pull/5633) when an editor preference is cleared.
- **[Memanto](https://github.com/moorcheh-ai/memanto)** — [Prevented memory exports from silently losing entries](https://github.com/moorcheh-ai/memanto/pull/2079) named Index or Log.
- **[Cockatrice](https://github.com/Cockatrice/Cockatrice)** — Fixed [deck copy limits](https://github.com/Cockatrice/Cockatrice/pull/7719), [reduced build memory](https://github.com/Cockatrice/Cockatrice/pull/7730) and [protected database updates](https://github.com/Cockatrice/Cockatrice/pull/7739). [All 20 merges](https://github.com/Cockatrice/Cockatrice/pulls?q=is%3Apr%20is%3Amerged%20author%3Awoahwhattheheck)
- **[Mercury](https://github.com/jejacks0n/mercury)** — Fixed [snippet registration](https://github.com/jejacks0n/mercury/pull/508) and [reloading](https://github.com/jejacks0n/mercury/pull/509) in the Rails editor.
- **[Ancient Beast](https://github.com/FreezingMoon/AncientBeast)** — Fixed [random unit selection](https://github.com/FreezingMoon/AncientBeast/pull/3213) and added [turn queue animations](https://github.com/FreezingMoon/AncientBeast/pull/3216).
- **[Startup Credits](https://github.com/sourcey/startup-credits)** — Added [CrocoClick](https://github.com/sourcey/startup-credits/pull/1420), [Coefficient](https://github.com/sourcey/startup-credits/pull/1426) and [erly WORKR](https://github.com/sourcey/startup-credits/pull/1430) offers to the [directory](https://sourcey.com/startup-credits). [All 5 merges](https://github.com/sourcey/startup-credits/pulls?q=is%3Apr%20is%3Amerged%20author%3Awoahwhattheheck)

</details>
