# Standalone StoreKitTest finish control

This simulator-only app is not a Chang Dao target or release candidate. It
links no project frameworks and uses its own inert bundle and SKU identities.
It reproduces the StoreKit completion check without ReaderRoot, StoreModel,
the app delegate, or the production catalog. No Apple account is needed.

Use a dedicated iOS simulator with no live purchasing tests, and an
ad-hoc signed simulator build. Run each arm in a fresh test process.

```sh
xcodegen generate --spec scripts/store/storekit-minimal/project.yml
DESTINATION="platform=iOS Simulator,id=<dedicated-simulator-UDID>"
DERIVED="$PWD/.local/MinimalStoreKitDerivedData"
xcodebuild build-for-testing \
  -project scripts/store/storekit-minimal/MinimalStoreKitQA.xcodeproj \
  -scheme MinimalStoreKitQA -destination "$DESTINATION" \
  -derivedDataPath "$DERIVED" -parallel-testing-enabled NO \
  CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-
```

Use the resulting `MinimalStoreKitQA_*.xctestrun` with
`xcodebuild test-without-building -xctestrun <path> -destination "$DESTINATION"`.
Add `-parallel-testing-enabled NO -test-timeouts-enabled YES
-default-test-execution-time-allowance 60 -maximum-test-execution-time-allowance 60`
to bound an unreturned checkout. Run separately with one of:

- `-only-testing:MinimalStoreKitQATests/FinishTests/testProductPurchaseFinish`
- `-only-testing:MinimalStoreKitQATests/FinishTests/testInjectedPurchaseFinish`
- `-only-testing:MinimalStoreKitQATests/FinishTests/testReturnedAfterLookupFinish`
- `-only-testing:MinimalStoreKitQATests/FinishTests/testLatestAfterLookupFinish`

The last two cases both call `Product.purchase()` and reread the same
verified transaction via `Transaction.latest`. They differ only in the
value passed to the one checkout `finish()`: the returned purchase or
the reread transaction. Run them in both orders on the same build.

Each arm must first prove verified `.xcode` routing and catalog/transaction
identity. Missing fixture, mismatched price, or missing verification stops
the test; those failures do not reproduce the completion symptom. Never
enter account credentials or confirm a non-test purchase. The assertion is
that the exact transaction is absent from `Transaction.unfinished` after
finish, not just that the app could read a verified purchase result. No
result here establishes TestFlight or production payment acceptance.
The test observer only drains updates: it never grants or finishes anything.
