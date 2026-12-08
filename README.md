# Nix-based container image sample

このリポジトリは、Nixpkgs の `dockerTools.buildLayeredImage` でベース、Ruby、Rails、socat のコンテナイメージをビルドし、GitHub Container Registry（GHCR）に公開します。各公開タグは `linux/amd64` と `linux/arm64` に対応します。

[SBOM・脆弱性レポートを見る](https://nezymaky.github.io/nix-based-container-image-sample/)

## イメージを使う

Docker は、対応版の公開タグから実行環境に合うイメージを自動で選びます。公開イメージの実行に Nix は不要です。

| 実行環境 | 必要なもの | 選ばれるイメージ |
| --- | --- | --- |
| Intel Mac | Docker Desktop | `linux/amd64` |
| Apple Silicon Mac | Docker Desktop | `linux/arm64` |
| Raspberry Pi | 64-bit Linux と Docker | `linux/arm64` |

Raspberry Pi の 32-bit OS（`linux/arm/v7`）は対象外です。

| イメージ | 親イメージ | 主な内容 | unstable のタグ | 安定版タグの例 |
| --- | --- | --- | --- | --- |
| ベース | — | BusyBox、curl、CA 証明書 | `latest`、`base` | `base-26.11.0` |
| Ruby | ベース | Ruby、RubyGems | `ruby` | `ruby-26.11.0` |
| Rails | Ruby | Rails と依存 gem | `rails` | `rails-26.11.0` |
| socat | ベース | socat | `socat` | `socat-26.11.0` |

```sh
image=ghcr.io/nezymaky/nix-based-container-image-sample
docker run --rm "$image:latest" curl -fsSI https://example.com
docker run --rm "$image:ruby" ruby --version
docker run --rm "$image:rails-26.11.0" rails --version
printf '%s\n' 'hello socat' | docker run --rm -i "$image:socat" socat -u STDIN STDOUT
```

安定版のタグは、両アーキテクチャ対応後に公開されたリリース番号に置き換えてください。公開タグに `linux/amd64` と `linux/arm64` が揃っているか確認するには、次を実行します。

```sh
docker buildx imagetools inspect "$image:rails"
```

## SBOM と脆弱性レポート

[GitHub Pages](https://nezymaky.github.io/nix-based-container-image-sample/) では、unstable の最新版と、公開済みの 26.11 系で最も新しいパッチ版をアーキテクチャ別に確認できます。各イメージのパッケージ一覧、脆弱性の深刻度と修正バージョン、元の JSON、生成元のコミットを掲載します。

過去のレポートは、GitHub にサインインして対象の実行を開き、**Artifacts** から `image-reports-amd64` または `image-reports-arm64` をダウンロードします。ZIP 内ではアーキテクチャの下に `latest/`（ベース）、`ruby/`、`rails/`、`socat/` があり、それぞれに次のファイルが入ります。[Actions の実行履歴](https://github.com/NezyMaky/nix-based-container-image-sample/actions/workflows/publish.yml)

| ファイル | 内容 |
| --- | --- |
| `sbom.spdx.json` | Syft が生成した SPDX 形式の SBOM |
| `sbom.syft.json` | Grype に渡す Syft 形式の SBOM |
| `vulnerabilities.json` | Grype の脆弱性チェック結果 |

検出結果はスキャン時点の脆弱性データベースと照合範囲に依存します。Nixpkgs が個別に適用した修正は、上流のバージョン情報だけでは判定できない場合があります。[Anchore の Nix 対応](https://oss.anchore.com/docs/capabilities/nix/)

## ローカルでビルド・検証

x86_64 または aarch64 の Linux 上で Nix と Docker を使います。macOS からビルドする場合は、対応する Linux ビルダーを使います。次は unstable のベースをビルドし、依存している OpenSSL を確認する例です。

```sh
nix --extra-experimental-features 'nix-command flakes' build path:.#base -o result-base
docker load -i result-base
docker run --rm nix-based-container-image-sample:latest curl --version
```

| イメージ | unstable のビルド対象 | 26.11 のビルド対象 | `docker load` 後のタグ |
| --- | --- | --- | --- |
| ベース | `base` | `stable-base` | `latest` |
| Ruby | `ruby` | `stable-ruby` | `ruby` |
| Rails | `rails` | `stable-rails` | `rails` |
| socat | `socat` | `stable-socat` | `socat` |

ローカルでは両ラインが同じタグを使うため、確認対象を `docker load` してから実行してください。

### レポートを生成する

対象を Docker に読み込んだあと、Nix の開発シェルで Syft と Grype を実行します。26.11 のツールを使う場合は `develop path:.#stable` を指定します。

```sh
nix --extra-experimental-features 'nix-command flakes' develop path:.
tag=latest
report_dir="reports/$tag"
mkdir -p "$report_dir"
syft "docker:nix-based-container-image-sample:$tag" \
  -o "syft-json=$report_dir/sbom.syft.json" \
  -o "spdx-json=$report_dir/sbom.spdx.json"
grype "sbom:$report_dir/sbom.syft.json" -o json > "$report_dir/vulnerabilities.json"
```

SBOM から、ベースイメージの OpenSSL バージョンと、Ruby イメージで追加されたパッケージを確認できます。パッケージ一覧を比較するには、上の手順で `tag=ruby` のレポートも生成します。

```sh
jq -r '[.artifacts[] | select(.type == "nix" and .name == "openssl") | .version] | unique[]' \
  reports/latest/sbom.syft.json
jq -rs 'map([.artifacts[] | select(.type == "nix") | "\(.name)@\(.version)"] | unique) | .[1] - .[0] | .[]' \
  reports/latest/sbom.syft.json reports/ruby/sbom.syft.json
```

## メンテナンスと公開

デフォルトブランチは `26.11` とし、共通の変更はまず `26.11` に取り込みます。unstable にも反映するときは、PR の **base** を `main`、**compare** を `26.11` にしてマージします。マージ後の `main` への push が unstable の最新版を更新します。

### Nixpkgs の更新

各ラインの Nixpkgs は `flake.lock` で固定されています。OpenSSL には各ラインの標準パッケージを使います。将来ほかのパッケージを個別に固定する場合は、対象を差し替える Nixpkgs オーバーレイを追加できます。

| ライン | 更新するブランチ | 入力の更新コマンド |
| --- | --- | --- |
| unstable | `main` | `nix flake update nixpkgs` |
| 26.11 | `26.11` | `nix flake update nixpkgs-stable` |

更新後は `flake.lock` の差分とイメージの動作を確認してから、そのブランチにコミットします。

### GHCR に公開

- **unstable** は `main` への push で `latest`、`base`、`ruby`、`rails`、`socat` を更新します。
- **安定版**は `26.11` ブランチのコミットに付けた `v26.11.x` タグの push で公開します。GHCR タグは `rails-26.11.0` の形式です。リリースのたびに新しいパッチ番号を使います。

手動リリースは **Actions → Publish images → Run workflow** で `26.11` を選び、`tag` に `v26.11.0` などを入力します。その時点のリモート `26.11` の先端にタグを付け、同じ実行でビルド・スキャン・公開を行います。

公開ワークフローは次の順に実行します。

1. `prepare` が対象コミットとリリースラインを決めます。タグを作る `create-release-tag` ジョブは手動リリースでのみ実行されます。
2. `build` が `amd64` と `arm64` の Linux ランナーでそれぞれビルド・動作確認・スキャンを行います。
3. 両方のビルドが成功すると、`publish` が中間タグ `build-*` のイメージをインデックスにまとめ、同じ GHCR 公開タグから取得できるようにします。
4. `publish-reports` が公開済みのイメージに対応するレポートを `report-data` ブランチに保存し、Pages を更新します。

安定版を両アーキテクチャで公開するには、リリースタグを作る前にマルチアーキテクチャ対応の変更を `26.11` ブランチへ反映します。

コマンドラインから公開する場合も、同じブランチのコミットをタグ付けします。

```sh
git fetch origin 26.11
git tag v26.11.0 origin/26.11
git push origin v26.11.0
```

### 初回セットアップ

1. 公開ワークフローを含む `26.11` ブランチを GitHub に push し、リポジトリの **Settings → Default branch** で選択します。
2. **Settings → Pages → Build and deployment → Source** で **GitHub Actions** を選択します。`github-pages` 環境でデプロイ元を制限している場合は、ブランチ `main` と `26.11`、タグ `v26.11.*` を許可します。
3. イメージを認証なしで pull できるようにする場合は、初回公開後に GitHub Packages の可視性を **Public** に変更します。

### イメージを追加する

[images/](images) に各イメージの定義があり、[flake.nix](flake.nix) の `makeImages` が両ラインに共通の定義を読み込みます。たとえば Python イメージを追加するなら、`images/python.nix` に `fromImage = baseImage` と `contents = [ pkgs.python3 ]` を指定します。Ruby と Python を同じイメージに入れる場合は、追加パッケージを `[ pkgs.ruby pkgs.python3 ]` にします。

新しいイメージは `flake.nix` の両ラインに登録し、[公開ワークフロー](.github/workflows/publish.yml) のビルド・確認・スキャン・公開対象と、[レポート生成スクリプト](scripts/render-reports.py) の表示対象に加えます。

## ライセンス

このリポジトリのソースコードは [Apache License 2.0](LICENSE) で提供します。コンテナに収録する各パッケージには、それぞれのライセンスが適用されます。
