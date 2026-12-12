# RuiGram integration

Development branch, based on the existing OwpenGram fork. Do not deploy as a finished release.

## Components
- Server: this Go / PostgreSQL repository, retaining its existing server-side authorization and StarGift catalog.
- Android: https://github.com/porizen9-afk/owpengram-android-client/tree/ruigram/integration
- Windows: https://github.com/porizen9-afk/owpengram-desktop-client/tree/ruigram/integration
- Web: the upstream embedded OwpenGram client; rebranding remains to be done.

## Collectible gifts
See [gift-packs.md](gift-packs.md). A fresh server has no catalog. Use an authorized pack containing pack.json and the actual Lottie/TGS assets, validate with the import preview, then publish deliberately. No custom catalog is installed here.

StaticGram has public client-side gift views, not a confirmed public server catalog:
- https://github.com/serrov3061/Static-Android (GPL-2.0)
- https://github.com/serrov3061/Static-Desktop (GPL-3.0)

The full official or StaticGram collectible model/pattern/backdrop catalog was not found in these trees. Do not substitute invented assets or claim on-chain ownership. Keep Stars and collectibles internal and non-redeemable; no real-payment integration.

## Before deployment
Set the server identity, your own public hostname, download URL and passkey relying-party ID in the setup wizard/config. Generate independent secrets and signing keys. Use only a verified server address and keep operator permissions server-side. The development client build does not establish protocol compatibility or verify the gift lifecycle. Test on a separate local instance before deploying; retain upstream notices and observe the GPL requirements for distributed client changes.
