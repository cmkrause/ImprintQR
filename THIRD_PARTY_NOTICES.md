# ImprintQR third-party notices

The MIT license covers original ImprintQR contributions. Third-party components retain their respective licenses. Development included AI-assisted programming and testing. Aaron Parecki’s [Vanity-QRCODE](https://aaronparecki.com/2015/10/05/12/fun-with-qr-codes) inspired the lettering concept.

## Font

Copyright 2026 The Tiny5 Project Authors ([source](https://github.com/Gissio/font_Tiny5)). Tiny5 and its generated compact bitmap conversion are distributed under [SIL OFL 1.1](assets/fonts/Tiny5/OFL.txt). See the [source record](assets/fonts/Tiny5/SOURCE.md) for the pinned BDF and conversion details. Python includes Tiny5-OFL.txt. The site and JavaScript distributions include the license alongside and inside the bundles.

## Browser distributions

The build reads license text from the locked packages, retains the following attributions in both JavaScript entry points and Studio, and writes THIRD_PARTY_NOTICES.txt alongside them.

- [qrcode](https://github.com/soldair/node-qrcode), MIT. Copyright (c) 2011 and 2012 Ryan Day. Based on QRCode for JavaScript, Copyright (c) 2009 Kazuhiko Arase.
- [dijkstrajs](https://github.com/tcort/dijkstrajs), MIT. Copyright (C) 2008 Wyatt Baldwin.
- [jsQR](https://github.com/cozmo/jsQR), Apache-2.0. The distributed library is bundled and minified by ImprintQR.
- Studio additionally includes [React, React DOM and Scheduler](https://github.com/facebook/react), MIT. Copyright (c) Meta Platforms, Inc. and affiliates.

## Python dependencies

Python installs qrcode, Segno, Pillow and zxing-cpp separately. Their original licenses and notices accompany their respective distributions. Build and test tools are not shipped as part of the library.
