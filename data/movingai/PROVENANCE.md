# MovingAI Benchmark Provenance

Source: Nathan R. Sturtevant, *Benchmarks for Grid-Based Pathfinding*, IEEE Transactions on Computational Intelligence and AI in Games, 4(2):144-148, 2012.
- Room maps: https://movingai.com/benchmarks/room/index.html (`room-map.zip`)
- Maze maps: https://movingai.com/benchmarks/maze/index.html (`maze-map.zip`)

All `.map` files in this directory are unmodified upstream MovingAI maps.
Split hygiene: `*_001.map` / `*-1.map` are reserved strictly for `manifests/tuning.json`; `*_000.map` / `*-0.map` are reserved for `manifests/report.json` and `manifests/partial_block.json`.

| File | Archive | Split | SHA-256 |
|---|---|---|---|
| `8room_000.map` | `room-map.zip` | report / partial_block | `a4bb11d357f47295a07f2f57cd40fca4853fbe87dd476b9a53e3430739e07b99` |
| `8room_001.map` | `room-map.zip` | tuning | `c8d0d1199d54463f8e5b43675267c74b033a1c97838bea30edf1a0e3f613bfb3` |
| `16room_000.map` | `room-map.zip` | report / partial_block | `efe1156993b2b96df1b23ce4f0f89d4c66b77051d9484efefa93899b141458af` |
| `16room_001.map` | `room-map.zip` | tuning | `4e844b0cb1689bd412f60e8948ee07662fd638ed17348f5ddbc97b406db223e0` |
| `32room_000.map` | `room-map.zip` | report / partial_block | `57fe06dadf5caa09c45e823521fc548398a1ebcc1c7dd89ffcee049146b88db9` |
| `maze512-1-0.map` | `maze-map.zip` | report / partial_block | `4a053733e15477598968ae98fa1508d8a14d6181bcb3d79ca26c427904acc985` |
| `maze512-1-1.map` | `maze-map.zip` | tuning | `1e20f986e3335cbaaee0d6d8804924153eaf5a1bb0d70ae1ef8ce877805d9131` |
| `maze512-2-0.map` | `maze-map.zip` | report / partial_block | `0448e934dd39d0808fe53d0b8da30f6e32ed43f739034fd279f5032ff2148400` |
| `maze512-2-1.map` | `maze-map.zip` | tuning | `4da4171f731b545e03bd717220a069a0fcf1b6b3ca2c536b5c804cc1026a1061` |
| `maze512-4-0.map` | `maze-map.zip` | report / partial_block | `81a79c24f861caca0baed82d9569ffe1adf1a05bd326f4239dc3d6dc72d807b7` |
| `maze512-8-0.map` | `maze-map.zip` | report / partial_block | `0acd62f4e854db729240f49896b6bdc6f5127ec32d2d3f14c43f56ad99a39ecc` |
