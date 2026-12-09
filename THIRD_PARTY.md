# Third-party files

RuleCheck's study data include 75 agent instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/*.mdc`) copied verbatim from 47 public GitHub repositories, each at a pinned commit, under `corpus/`, `dev/` and `gate/` (one folder per source repo, named `owner__name`). They are used only as study material: the rules in them are parsed, compiled into checks and measured. They are not part of RuleCheck's own code, and RuleCheck's MIT licence does not apply to them: each stays under its own repository's licence, listed below.

Licences were read from each repository's licence file **at the pinned commit** (`tools/third_party.py`, 2026-12-09); `data/third_party.json` records the same with the sha256 of every copied file.

- MIT: 29 source entries; Apache-2.0: 18; BSD: 0; other or none: 0.
- The MIT and Apache License 2.0 texts are reproduced at the end of this file. Copyright lines are as in each repository's licence file. Apache `NOTICE` files, where a repository has one, are reproduced in full.
- The files are unmodified copies.

| repository | commit | licence | copyright | copied files |
|---|---|---|---|---|
| [angular/angular](https://github.com/angular/angular/tree/37fba39d56fd05c71b39eaa5ebb3d1760863f1f9) | `37fba39d56fd` | MIT (`LICENSE`) | Copyright (c) 2010-2026 Google LLC. https://angular.dev/license | `corpus/angular__angular/AGENTS.md` |
| [anomalyco/opencode](https://github.com/anomalyco/opencode/tree/e243abbfa874e25940e4c83e020c4b7d4cf2ada1) | `e243abbfa874` | MIT (`LICENSE`) | Copyright (c) 2025 opencode | `dev/anomalyco__opencode/AGENTS.md` |
| [ant-design/ant-design](https://github.com/ant-design/ant-design/tree/4333525f4c6be21bad365f1f2b2a0dbeb48c8af5) | `4333525f4c6b` | MIT (`LICENSE`) | Copyright (c) 2015-present Ant UED, https://xtech.antfin.com/ | `corpus/ant-design__ant-design/AGENTS.md`<br>`corpus/ant-design__ant-design/CLAUDE.md` |
| [astral-sh/uv](https://github.com/astral-sh/uv/tree/03d0f8f8fec327067e9295136b3308018d76faee) | `03d0f8f8fec3` | Apache-2.0 (`LICENSE-APACHE`) | (no copyright line in the licence file) | `corpus/astral-sh__uv/AGENTS.md` |
| [bytedance/deer-flow](https://github.com/bytedance/deer-flow/tree/80ffe5163bc820748ebf116c743865ef3648f54f) | `80ffe5163bc8` | MIT (`LICENSE`) | Copyright (c) 2025 Bytedance Ltd. and/or its affiliates<br>Copyright (c) 2025-2026 DeerFlow Authors | `corpus/bytedance__deer-flow/AGENTS.md`<br>`corpus/bytedance__deer-flow/CLAUDE.md` |
| [career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops/tree/81f57923f13f8ef594bbc00d23900632379adaf4) | `81f57923f13f` | MIT (`LICENSE`) | Copyright (c) 2026 Santiago Fernández de Valderrama | `corpus/career-ops-hq__career-ops/AGENTS.md`<br>`corpus/career-ops-hq__career-ops/CLAUDE.md`<br>`corpus/career-ops-hq__career-ops/GEMINI.md` |
| [cheaper-inference/OmniRoute](https://github.com/cheaper-inference/OmniRoute/tree/c99dcd69fab729a441607061fdefffa1efc057ef) | `c99dcd69fab7` | MIT (`LICENSE`) | Copyright (c) 2026 Cheaper Inference - Created by Diego Souza https://github.com/diegosouzapw | `corpus/cheaper-inference__OmniRoute/AGENTS.md`<br>`corpus/cheaper-inference__OmniRoute/CLAUDE.md`<br>`corpus/cheaper-inference__OmniRoute/GEMINI.md` |
| [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph/tree/2571b3d11a82e945527ae2138d3f8ffa0cd89267) | `2571b3d11a82` | MIT (`LICENSE`) | Copyright (c) 2026 Colby Mchenry | `gate/colbymchenry__codegraph/AGENTS.md`<br>`gate/colbymchenry__codegraph/CLAUDE.md` |
| [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness/tree/da0d9842537f4ce472691d53ad9467eaa5a0b0a8) | `da0d9842537f` | MIT (`LICENSE`) | Copyright (c) 2026 DeepSeek | `dev/deepseek-ai__deepseek-harness/AGENTS.md` |
| [Egonex-AI/Understand-Anything](https://github.com/Egonex-AI/Understand-Anything/tree/b232f356446295e4eaa05b9b285e08ce5cd5e8a0) | `b232f3564462` | MIT (`LICENSE`) | Copyright (c) 2026 Yuxiang Lin<br>Copyright (c) 2026 Infinite Universe, Inc. | `corpus/Egonex-AI__Understand-Anything/CLAUDE.md` |
| [emcie-co/parlant](https://github.com/emcie-co/parlant/tree/81f79b7bb4df47569cb70d429bbe5c32d2631925) | `81f79b7bb4df` | Apache-2.0 (`LICENSE`) | Copyright 2025 Emcie Co Ltd. | `gate/emcie-co__parlant/AGENTS.md` |
| [exo-explore/exo](https://github.com/exo-explore/exo/tree/a60b95698ca81737d367443674dd5563cbc9559b) | `a60b95698ca8` | Apache-2.0 (`LICENSE`) | Copyright 2025 Exo Technologies Ltd | `gate/exo-explore__exo/.cursorrules`<br>`gate/exo-explore__exo/AGENTS.md` |
| [gohugoio/hugo](https://github.com/gohugoio/hugo/tree/11898832e075404247e5de9b126f41291d111925) | `11898832e075` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `corpus/gohugoio__hugo/AGENTS.md` |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes/tree/f00fff5892cc5d1300bf408f2ebaa037bd419956) | `f00fff5892cc` | Apache-2.0 (`LICENSE`) | Copyright 2026 HeyGen, Inc. | `corpus/heygen-com__hyperframes/AGENTS.md`<br>`corpus/heygen-com__hyperframes/CLAUDE.md` |
| [home-assistant/core](https://github.com/home-assistant/core/tree/7bfa817d6103dbca234474db032b6ba8c0f8f1f1) | `7bfa817d6103` | Apache-2.0 (`LICENSE.md`) | (no copyright line in the licence file) | `corpus/home-assistant__core/AGENTS.md` |
| [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master/tree/5f2ce775eec40082777c20f5d519ea2b6907fd38) | `5f2ce775eec4` | MIT (`LICENSE`) | Copyright (c) 2025-2026 Hugo He | `corpus/hugohe3__ppt-master/AGENTS.md`<br>`corpus/hugohe3__ppt-master/CLAUDE.md` |
| [infiniflow/ragflow](https://github.com/infiniflow/ragflow/tree/ab0327fd7c51386d961ee506ad16016c96d335a5) | `ab0327fd7c51` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `corpus/infiniflow__ragflow/AGENTS.md` |
| [jesseduffield/lazygit](https://github.com/jesseduffield/lazygit/tree/04325fff5c79c357c3935ac698d6c01a06755d2d) | `04325fff5c79` | MIT (`LICENSE`) | Copyright (c) 2018 Jesse Duffield | `corpus/jesseduffield__lazygit/AGENTS.md`<br>`corpus/jesseduffield__lazygit/CLAUDE.md` |
| [Kilo-Org/kilocode](https://github.com/Kilo-Org/kilocode/tree/e3dedc5ab692910962d10905a4d7a8b68727d98e) | `e3dedc5ab692` | MIT (`LICENSE`) | Copyright (c) 2026 Kilo Code<br>Copyright (c) 2025 opencode | `gate/Kilo-Org__kilocode/AGENTS.md` |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph/tree/c3c96aea56269a2f1c4cc546b5b25547dd27bfaa) | `c3c96aea5626` | MIT (`LICENSE`) | Copyright (c) 2024 LangChain, Inc. | `gate/langchain-ai__langgraph/AGENTS.md` |
| [localsend/localsend](https://github.com/localsend/localsend/tree/2da80e7877490586e5352262a3d96b59279b2c2a) | `2da80e787749` | Apache-2.0 (`LICENSE`) | Copyright 2022-2026 Tien Do Nam | `corpus/localsend__localsend/AGENTS.md`<br>`corpus/localsend__localsend/CLAUDE.md` |
| [louislam/uptime-kuma](https://github.com/louislam/uptime-kuma/tree/d8e08ffb17a8ce7bfffaf362e303fb4f60be2048) | `d8e08ffb17a8` | MIT (`LICENSE`) | Copyright (c) 2021 Louis Lam | `corpus/louislam__uptime-kuma/AGENTS.md`<br>`corpus/louislam__uptime-kuma/CLAUDE.md` |
| [marimo-team/marimo](https://github.com/marimo-team/marimo/tree/748136961df0b38703f1306b815d152c49d29582) | `748136961df0` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `gate/marimo-team__marimo/AGENTS.md`<br>`gate/marimo-team__marimo/CLAUDE.md` |
| [MemPalace/mempalace](https://github.com/MemPalace/mempalace/tree/f7f28547de0d2ef8f4285b57adff113e3c9a9f23) | `f7f28547de0d` | MIT (`LICENSE`) | Copyright (c) 2026 MemPalace Contributors | `gate/MemPalace__mempalace/CLAUDE.md` |
| [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid/tree/07a4df85aabd3a72b192095706fdc4f9eeb6602c) | `07a4df85aabd` | MIT (`LICENSE`) | Copyright (c) 2014 - 2022 Knut Sveidqvist | `corpus/mermaid-js__mermaid/AGENTS.md`<br>`corpus/mermaid-js__mermaid/CLAUDE.md` |
| [microsoft/ML-For-Beginners](https://github.com/microsoft/ML-For-Beginners/tree/8e5c0dfffdb56181450363f9ccd880bc69737ae8) | `8e5c0dfffdb5` | MIT (`LICENSE`) | Copyright (c) Microsoft Corporation. | `corpus/microsoft__ML-For-Beginners/AGENTS.md` |
| [microsoft/playwright](https://github.com/microsoft/playwright/tree/2cfa0bc6777a4b385a39d02c398738c850f03602) | `2cfa0bc6777a` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `corpus/microsoft__playwright/AGENTS.md` |
| [microsoft/Web-Dev-For-Beginners](https://github.com/microsoft/Web-Dev-For-Beginners/tree/93b9967af14efd43246c713217dad40d7c27c2f5) | `93b9967af14e` | MIT (`LICENSE`) | Copyright (c) Microsoft Corporation. | `corpus/microsoft__Web-Dev-For-Beginners/AGENTS.md` |
| [mui/material-ui](https://github.com/mui/material-ui/tree/eb5ec306519d879f57f56d2ee104a8ec395fc1b5) | `eb5ec306519d` | MIT (`LICENSE`) | Copyright (c) 2014 Call-Em-All | `corpus/mui__material-ui/AGENTS.md`<br>`corpus/mui__material-ui/CLAUDE.md` |
| [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent/tree/8fcabfdc170bcd2ddeb381bd00918a7c39f24a6e) | `8fcabfdc170b` | MIT (`LICENSE`) | Copyright (c) 2025 Nous Research | `dev/NousResearch__hermes-agent/AGENTS.md` |
| [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology/tree/63383ad84f660c3e5ca8bf85d6df22cc46c7312e) | `63383ad84f66` | Apache-2.0 (`LICENSE`) | Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES. All rights reserved. | `gate/NVIDIA__auto-ontology/AGENTS.md`<br>`gate/NVIDIA__auto-ontology/CLAUDE.md` |
| [nvm-sh/nvm](https://github.com/nvm-sh/nvm/tree/c5ed25a2e1bd700c9998db89810a08ff2e2b4621) | `c5ed25a2e1bd` | MIT (`LICENSE.md`) | Copyright (c) 2010 Tim Caswell<br>Copyright (c) 2014 Jordan Harband | `corpus/nvm-sh__nvm/AGENTS.md` |
| [opencv/opencv](https://github.com/opencv/opencv/tree/3b1611ef32d358924ae1bc027d5dedb47f18b539) | `3b1611ef32d3` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `corpus/opencv__opencv/AGENTS.md` |
| [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands/tree/fff263e1c68fb6dee971b2348620783f584dadbc) | `fff263e1c68f` | MIT (`LICENSE`) | Copyright © 2025 OpenHands contributors | `corpus/OpenHands__OpenHands/AGENTS.md` |
| [palantir/blueprint](https://github.com/palantir/blueprint/tree/b48e8a3bb4587fcf02f38adcb72b194ce9efcf1b) | `b48e8a3bb458` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `gate/palantir__blueprint/AGENTS.md` |
| [pingdotgg/t3code](https://github.com/pingdotgg/t3code/tree/d8e049f9ed80700dbe21eb33a4f3f4922148c6e0) | `d8e049f9ed80` | MIT (`LICENSE`) | Copyright (c) 2026 T3 Tools Inc. | `corpus/pingdotgg__t3code/.cursor__rules__cursor-cloud.mdc`<br>`corpus/pingdotgg__t3code/AGENTS.md`<br>`corpus/pingdotgg__t3code/CLAUDE.md` |
| [recharts/recharts](https://github.com/recharts/recharts/tree/8c8ebc789b3e77b06328bab4d80f1b843ba68f84) | `8c8ebc789b3e` | MIT (`LICENSE`) | Copyright (c) 2015-present recharts | `gate/recharts__recharts/AGENTS.md` |
| [rtk-ai/rtk](https://github.com/rtk-ai/rtk/tree/15bbde24ccd73d2c823edafad5037915133fed47) | `15bbde24ccd7` | Apache-2.0 (`LICENSE`) | Copyright 2026 RTK AI Labs | `corpus/rtk-ai__rtk/CLAUDE.md` |
| [ruvnet/ruflo](https://github.com/ruvnet/ruflo/tree/89c295b80a99d3c116798c1a59d93f19c214ddbe) | `89c295b80a99` | MIT (`LICENSE`) | Copyright (c) 2024-2026 ruvnet | `corpus/ruvnet__ruflo/AGENTS.md`<br>`corpus/ruvnet__ruflo/CLAUDE.md` |
| [storybookjs/storybook](https://github.com/storybookjs/storybook/tree/925c7d74b76dc291e1922eceafefe54af7dc2cde) | `925c7d74b76d` | MIT (`LICENSE`) | Copyright (c) 2024 Storybook | `corpus/storybookjs__storybook/.cursor__rules__cursor-cloud.mdc`<br>`corpus/storybookjs__storybook/.cursor__rules__spy-mocking.mdc`<br>`corpus/storybookjs__storybook/.cursorrules`<br>`corpus/storybookjs__storybook/AGENTS.md` |
| [storytold/photocraft](https://github.com/storytold/photocraft/tree/94db50ca84ac3fe763ad523fb4f88108726818dc) | `94db50ca84ac` | Apache-2.0 (`LICENSE-APACHE`) | (no copyright line in the licence file) | `corpus/storytold__photocraft/AGENTS.md`<br>`corpus/storytold__photocraft/CLAUDE.md` |
| [supabase/supabase](https://github.com/supabase/supabase/tree/9140cc71a49e5d90fd83ce740655bb5c661ec2ff) | `9140cc71a49e` | Apache-2.0 (`LICENSE`) | Copyright 2024 Supabase | `dev/supabase__supabase/AGENTS.md`<br>`dev/supabase__supabase/CLAUDE.md` |
| [sveltejs/svelte](https://github.com/sveltejs/svelte/tree/653d2d0216a2c45b61b762421caaf0bd8b8104a4) | `653d2d0216a2` | MIT (`LICENSE.md`) | Copyright (c) 2016-2026 [Svelte Contributors](https://github.com/sveltejs/svelte/graphs/contributors) | `corpus/sveltejs__svelte/AGENTS.md` |
| [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem/tree/b1887292f0eb8026d74f7c23f32c1ca879291e70) | `b1887292f0eb` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `dev/thedotmack__claude-mem/AGENTS.md`<br>`dev/thedotmack__claude-mem/CLAUDE.md` |
| [ueberdosis/tiptap](https://github.com/ueberdosis/tiptap/tree/484adbeeb15597750cc93cf9b9c733db65a7cea4) | `484adbeeb155` | MIT (`LICENSE.md`) | Copyright (c) 2025, Tiptap GmbH | `gate/ueberdosis__tiptap/AGENTS.md` |
| [virgiliojr94/book-to-skill](https://github.com/virgiliojr94/book-to-skill/tree/7675fe1c59cd0999953a0935c5617185370724e9) | `7675fe1c59cd` | MIT (`LICENSE.md`) | Copyright (c) 2025 virgiliojr94 | `gate/virgiliojr94__book-to-skill/AGENTS.md`<br>`gate/virgiliojr94__book-to-skill/CLAUDE.md` |
| [vllm-project/vllm](https://github.com/vllm-project/vllm/tree/b338d2085f78c39e0085b80daf79ba70f7021fc0) | `b338d2085f78` | Apache-2.0 (`LICENSE`) | (no copyright line in the licence file) | `corpus/vllm-project__vllm/AGENTS.md`<br>`corpus/vllm-project__vllm/CLAUDE.md` |

## Apache NOTICE files

### microsoft/playwright (`NOTICE` at `2cfa0bc6777a`)

```
Playwright
Copyright (c) Microsoft Corporation

This software contains code derived from the Puppeteer project (https://github.com/puppeteer/puppeteer),
available under the Apache 2.0 license (https://github.com/puppeteer/puppeteer/blob/master/LICENSE).
```

### storytold/photocraft (`NOTICE` at `94db50ca84ac`)

```
PhotoCraft
Copyright (c) 2026 ArtCraft Team and the PhotoCraft contributors.
Licensed under the MIT License or the Apache License, Version 2.0, at your option
(LICENSE-MIT, LICENSE-APACHE).

The ArtCraft name, wordmark and logos in docs/brand/ are trademarks of the ArtCraft Team. They are
not open source and are not covered by the license above; their terms are in
docs/brand/LICENSE-brand.txt.

Third-party material

This product bundles third-party material under its own licenses, listed below. The per-file
list (author, source, license) is in ATTRIBUTION.md.

Inter font (assets/fonts/Inter-*.ttf) — SIL Open Font License 1.1. See assets/fonts/OFL-Inter.txt.
JetBrains Mono font (assets/fonts/JetBrainsMono-Regular.ttf) — SIL Open Font License 1.1. See assets/fonts/OFL-JetBrainsMono.txt.
Lucide icons (assets/icons/*.svg, except slice-knife.svg) — ISC; icons derived from Feather also MIT. See assets/icons/LICENSE-lucide.txt.
SCOWL English word list (assets/dict/en_US-scowl-50.txt.gz) — SCOWL license. See assets/dict/LICENSE-SCOWL.txt.
libfacedetection face detection weights and network (crates/algo/data/libfacedetection.bin, crates/algo/src/faces/cnn.rs) — BSD-3-Clause, Copyright (c) 2015-2019, Shiqi Yu, all rights reserved. See crates/algo/data/LICENSE-libfacedetection.txt.
Interface translations (embedded at build time from storytold/craft-i18n locales/<code>/common.tsv and photocraft.tsv, at the commit in craft-i18n.rev) — MIT OR Apache-2.0, Copyright (c) 2026 ArtCraft Team and the craft-i18n contributors; the license texts are the same as LICENSE-MIT and LICENSE-APACHE. Per-language credits and provenance: https://github.com/storytold/craft-i18n/blob/main/ATTRIBUTION.md

Builds made with craft-fonts (CRAFT_FONTS_DIR; all official releases) also embed the fonts listed in
https://github.com/storytold/craft-fonts/blob/main/ATTRIBUTION.md (today BIZ UDPGothic, Shippori Mincho and
BIZ UDMincho; not the web build), under the SIL Open Font License 1.1. Their licence texts
ship with the package as OFL-<family>.txt.

Linux and FreeBSD Wayland window decorations
-------------------------------------------
sctk-adwaita 0.10.1 (https://github.com/PolyMeilex/sctk-adwaita,
commit d5f343c45c04d4a026db57f76760819b7325db00) is used by winit on Linux
and FreeBSD for vector window controls. Its title-font features are disabled: no Cantarell
font is embedded by this dependency and no font file is added to this repo.

sctk-adwaita's MIT licence:

MIT License

Copyright (c) 2022 Bartłomiej Maryńczak

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

The egui-icons font subset is embedded from epaint_default_fonts by crates/ui-egui/build.rs
and registered in the native and web fallback stacks by crates/ui-egui/src/egui_fonts.rs.
It is a subset of emoji-icon-font by John Slegers; the same upstream MIT license applies.
Source: https://github.com/storytold/egui/tree/6d518fc799681571963842f95b55a6b68431b15a/crates/epaint_default_fonts/fonts
Original: https://github.com/jslegers/emoji-icon-font
The following notice is reproduced verbatim from emoji-icon-font-mit-license.txt:

MIT License

Copyright (c) 2014 John Slegers

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Optional PDF reader (craft-pdf)

PhotoCraft imports PDF pages through craft-pdf (https://github.com/storytold/craft-libs,
MIT OR Apache-2.0), pinned to revision c5a1cbfb5f9049f9270955caffb5bee5997aebf7. It vendors
Hayro 0.7.1, hayro-interpret 0.7.0, hayro-syntax 0.7.2, hayro-jbig2 0.3.0 and
hayro-cmap 0.1.0 (https://github.com/LaurenzV/hayro, MIT OR Apache-2.0). The reader bundles
the standard-14 Foxit fonts (BSD-3-Clause), Adobe CMaps (BSD-3-Clause) and a Compact ICC
profile by Clinton Ingram (CC0-1.0); per-file sources and hashes are in craft-libs
ATTRIBUTION.md. No PDF assets are copied into this repository, and PDFium is no longer used or
shipped.

Licence texts for the optional PDF reader

Hayro (MIT):
Copyright (c) The Hayro Authors

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Standard-14 Foxit fonts (BSD-3-Clause):
Copyright 2014 PDFium Authors. All rights reserved.

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

* Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.
* Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.
* Neither the name of Google Inc. nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

Adobe CMaps (BSD-3-Clause):
Copyright 1990-2023 Adobe. All rights reserved.

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.

Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

Neither the name of Adobe nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

Compact ICC profile: CC0 1.0 Universal (public domain dedication), by Clinton Ingram (saucecontrol/Compact-ICC-Profiles).

---

JPEG encoding dependency: jpeg-encoder 0.6.1

Source: https://crates.io/crates/jpeg-encoder/0.6.1
Declared license: (MIT OR Apache-2.0) AND IJG.
This software is based in part on the work of the Independent JPEG Group.

The MIT license and unaltered upstream IJG and SIMD notices follow. The Apache-2.0
alternative is also retained in licenses/jpeg-encoder-0.6.1 at the repository root.
The dependency is used unmodified; no encoder implementation is vendored here.

LICENSE-MIT

Copyright (c) 2021 Volker Ströbel <volkerstroebel@mysurdity.de>

Permission is hereby granted, free of charge, to any
person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the
Software without restriction, including without
limitation the rights to use, copy, modify, merge,
publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software
is furnished to do so, subject to the following
conditions:

The above copyright notice and this permission notice
shall be included in all copies or substantial portions
of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF
ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED
TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT
SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR
IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
Original src/fdct.rs opening notice

/*
 * Ported from mozjpeg to rust
 *
 * This file was part of the Independent JPEG Group's software:
 * Copyright (C) 1991-1996, Thomas G. Lane.
 * libjpeg-turbo Modifications:
 * Copyright (C) 2015, 2020, D. R. Commander.
 *
 * Conditions of distribution and use:
 * In plain English:
 *
 * 1. We don't promise that this software works.  (But if you find any bugs,
 *    please let us know!)
 * 2. You can use this software for whatever you want.  You don't have to pay us.
 * 3. You may not pretend that you wrote this software.  If you use it in a
 *    program, you must acknowledge somewhere in your documentation that
 *    you've used the IJG code.
 *
 * In legalese:
 *
 * The authors make NO WARRANTY or representation, either express or implied,
 * with respect to this software, its quality, accuracy, merchantability, or
 * fitness for a particular purpose.  This software is provided "AS IS", and you,
 * its user, assume the entire risk as to its quality and accuracy.
 *
 * This software is copyright (C) 1991-2020, Thomas G. Lane, Guido Vollbeding.
 * All Rights Reserved except as specified below.
 *
 * Permission is hereby granted to use, copy, modify, and distribute this
 * software (or portions thereof) for any purpose, without fee, subject to these
 * conditions:
 * (1) If any part of the source code for this software is distributed, then this
 * README file must be included, with this copyright and no-warranty notice
 * unaltered; and any additions, deletions, or changes to the original files
 * must be clearly indicated in accompanying documentation.
 * (2) If only executable code is distributed, then the accompanying
 * documentation must state that "this software is based in part on the work of
 * the Independent JPEG Group".
 * (3) Permission for use of this software is granted only if the user accepts
 * full responsibility for any undesirable consequences; the authors accept
 * NO LIABILITY for damages of any kind.
 *
 * These conditions apply to any software derived from or based on the IJG code,
 * not just to the unmodified library.  If you use our work, you ought to
 * acknowledge us.
 *
 * Permission is NOT granted for the use of any IJG author's name or company name
 * in advertising or publicity relating to this software or products derived from
 * it.  This software may be referred to only as "the Independent JPEG Group's
 * software".
 *
 * We specifically permit and encourage the use of this software as the basis of
 * commercial products, provided that all warranty or liability claims are
 * assumed by the product vendor.
 *
 * This file contains a slower but more accurate integer implementation of the
 * forward DCT (Discrete Cosine Transform).
 *
 * A 2-D DCT can be done by 1-D DCT on each row followed by 1-D DCT
 * on each column.  Direct algorithms are also available, but they are
 * much more complex and seem not to be any faster when reduced to code.
 *
 * This implementation is based on an algorithm described in
 *   C. Loeffler, A. Ligtenberg and G. Moschytz, "Practical Fast 1-D DCT
 *   Algorithms with 11 Multiplications", Proc. Int'l. Conf. on Acoustics,
 *   Speech, and Signal Processing 1989 (ICASSP '89), pp. 988-991.
 * The primary algorithm described there uses 11 multiplies and 29 adds.
 * We use their alternate method with 12 multiplies and 32 adds.
 * The advantage of this method is that no data path contains more than one
 * multiplication; this allows a very simple and accurate implementation in
 * scaled fixed-point arithmetic, with a minimal number of shifts.
 */

Original src/avx2/fdct.rs opening notice

/*
 * Ported from mozjpeg / jfdctint-avx2.asm to rust
 * Copyright 2009 Pierre Ossman <ossman@cendio.se> for Cendio AB
 * Copyright (C) 2009, 2016, 2018, 2020, D. R. Commander.
 *
 * Based on the x86 SIMD extension for IJG JPEG library
 * Copyright (C) 1999-2006, MIYASAKA Masaru.
 */
```

### thedotmack/claude-mem (`NOTICE` at `b1887292f0eb`)

```
Claude-Mem
Copyright 2026 Alex Newman

This product includes software developed for the Claude-Mem project.

Licensed under the Apache License, Version 2.0.

If other attributions are required by dependencies or included code, add them here.
```


## MIT License (text)

```
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Apache License 2.0

The full text is at https://www.apache.org/licenses/LICENSE-2.0 and in each Apache-2.0 repository's own licence file at the commit linked above.
