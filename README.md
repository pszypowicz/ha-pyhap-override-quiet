# ha-pyhap-override-quiet

> [!IMPORTANT]
> This repository is no longer necessary. Home Assistant 2026.12.0 and later include a patched HAP-python by default. The fix is [ikalchev/HAP-python#491](https://github.com/ikalchev/HAP-python/pull/491) in HAP-python 5.1.0. If you run one of these Home Assistant versions, follow [Removing the integration](#removing-the-integration) below.

A small Home Assistant custom component that removes false `pyhap.characteristic` ERROR lines from the log. HomeKit writes these lines each time it builds an alarm panel accessory with a limited `valid_values` set, for example a panel without `ARM_HOME`.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=pszypowicz&repository=ha-pyhap-override-quiet&category=integration)

The errors look like:

```
ERROR (MainThread) [pyhap.characteristic] SecuritySystemCurrentState: value=0 is an invalid value.
ERROR (MainThread) [pyhap.characteristic] SecuritySystemTargetState:  value=0 is an invalid value.
```

The integration works correctly. pyhap writes an ERROR line for a recovery path that it expects and handles. For background, read these issues:

- [ikalchev/HAP-python#473](https://github.com/ikalchev/HAP-python/issues/473)
- [home-assistant/core#130564](https://github.com/home-assistant/core/issues/130564)
- [home-assistant/core#156142](https://github.com/home-assistant/core/issues/156142)

## What this does

On HAP-python older than 5.1.0, the component replaces `Characteristic.override_properties` in `pyhap.characteristic` at startup. The new method does the membership check directly and does not call `valid_value_or_raise`. That method writes an ERROR line before it raises, even though the caller catches the error and recovers. The result is no false ERROR lines and the same behavior.

On HAP-python 5.1.0 and later, the component does not patch anything.

On every version, the component adds a notice under **Settings → System → Repairs**:

- On Home Assistant older than 2026.12.0, the notice asks you to update Home Assistant. The patch stays active until you do.
- On Home Assistant 2026.12.0 and later, the notice asks you to remove the integration. Its **Submit** button removes the integration entry.

An `INFO` log on every HA start shows which case applies:

```
INFO (MainThread) [custom_components.pyhap_override_quiet]
  pyhap.characteristic.Characteristic.override_properties patch active
```

To see more detail, set the log level of `custom_components.pyhap_override_quiet` to `debug` in the `logger:` section of `configuration.yaml`.

## Removing the integration

Do these steps after you update to Home Assistant 2026.12.0 or later.

1. Open **Settings → System → Repairs**, select **Remove the pyhap override_properties quiet patch**, and select **Submit**. This removes the integration entry.
2. Open HACS, find **pyhap override_properties quiet patch**, and select **Remove** in its 3-dot menu.
3. If your `configuration.yaml` has a `pyhap_override_quiet:` line, remove it.
4. Restart Home Assistant.

After the restart, the log has no `pyhap.characteristic ... invalid value` errors, because Home Assistant itself includes the fix.

## Install

You only need this integration on Home Assistant older than 2026.12.0. On 2026.12.0 and later, the **Add Integration** step stops with a message that the integration is not needed.

### Via HACS (recommended)

1. In Home Assistant, open HACS → 3-dot menu (top right) → **Custom repositories**.
2. Add `https://github.com/pszypowicz/ha-pyhap-override-quiet` with type **Integration**, then click **ADD**.
3. Find "pyhap override_properties quiet patch" in the HACS integrations list and click **Download**.
4. **Restart Home Assistant.**
5. Go to **Settings → Devices & Services → Add Integration**, search for **"pyhap override_properties quiet patch"** and click it. Select **Submit** on the form.
6. Make sure that the log has the `override_properties patch active` INFO line.

You do not need to change `configuration.yaml`. When you select **Add Integration**, the integration creates its entry. It allows only one instance.

### Manual

1. Download `pyhap_override_quiet.zip` from the [latest release](https://github.com/pszypowicz/ha-pyhap-override-quiet/releases/latest) and extract it into `/config/custom_components/pyhap_override_quiet/`.
2. Restart Home Assistant.
3. Settings → Devices & Services → Add Integration → pick **"pyhap override_properties quiet patch"** → select **Submit**.

### Upgrading from v1.0.x (which used configuration.yaml)

If your `configuration.yaml` has `pyhap_override_quiet: {}` and HAP-python is older than 5.1.0, HA moves it to an integration entry at the next start. Then you can remove the YAML line.

## Compatibility

Targets `pyhap` (HAP-python) as bundled with Home Assistant Core before 2026.12.0. The monkey-patch is a verbatim re-implementation of the fixed upstream method from HAP-python 5.1.0.

## Releasing

Releases carry a `pyhap_override_quiet.zip` asset, which HACS downloads (`zip_release` in `hacs.json`). To publish a release, bump `version` in `manifest.json`. Then push an annotated tag with the same version:

```
git tag -a v2.0.0 --cleanup=verbatim -F notes.md
git push origin v2.0.0
```

The `Release` workflow builds the zip from the tag and publishes the GitHub release. The tag subject becomes the release title, and the tag body becomes the release notes.

## Icon

The integration icon (`custom_components/pyhap_override_quiet/brand/icon.png` and `icon@2x.png`) is the `bug-check` glyph from [Material Design Icons](https://pictogrammers.com/library/mdi/) (Apache-2.0) on a neutral slate tile. The source SVG is `icon.svg`. The icon does not use Home Assistant or HomeKit branding. The [home-assistant/brands](https://github.com/home-assistant/brands) guideline does not allow Home Assistant branded images in custom integrations.

On Home Assistant 2026.3.0 and later, Home Assistant serves the icon from the integration's `brand/` directory through the Brands Proxy API. The HACS store gets icons from the `brands.home-assistant.io` CDN. The icon does not appear in the HACS list until HACS uses the proxy API or the brands repository adds this domain. This has no effect on how the integration works.

## License

MIT.
