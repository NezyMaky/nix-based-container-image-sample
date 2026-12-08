# Nix-based container image sample

Nixpkgs の `dockerTools.buildLayeredImage` で作る LT 用の `linux/amd64` イメージです。`fromImage` でベース（`latest`）→ Ruby（`ruby`）→ Rails（`rails`）の順にレイヤーを引き継ぎます。ベースには BusyBox、curl、CA 証明書を収録し、Ruby イメージは Ruby と RubyGems、Rails イメージは Rails とその依存 gem を追加します。

| 定義ファイル | 設定する内容 |
| --- | --- |
| [images/base.nix](images/base.nix) | 共通パッケージの `imagePackages` と共通環境変数の `imageEnv` |
| [images/ruby.nix](images/ruby.nix) | Ruby イメージに追加する `rubyPackages` |
| [images/rails.nix](images/rails.nix) | Ruby を親として Rails を追加する `railsPackages` |
| [flake.nix](flake.nix) | 各定義の読み込みとビルド対象の登録 |

## 言語ランタイムを追加する

たとえば Python イメージを追加するときは、`images/python.nix` で `fromImage = baseImage`、`tag = "python"`、`contents = [ pkgs.python3 ]` を指定します。Ruby と Python を同居させる場合も、同じベースを指定し、派生ファイルのパッケージ一覧を `[ pkgs.ruby pkgs.python3 ]` にします。各派生の `config.Env` には `baseEnv` を渡します。

`flake.nix` の `packages.${system}` に Ruby と同じ形で派生定義を登録すると、`nix build .#python` のようにビルドできます。追加したイメージを CI で公開する場合は、[publish.yml](.github/workflows/publish.yml) にビルド対象、動作確認コマンド、SBOM・スキャン・公開対象のタグを追加します。

## ビルドして実行

x86_64 Linux 上で Nix と Docker を使います。

```sh
nix --extra-experimental-features 'nix-command flakes' build path:.#base -o result-base
nix --extra-experimental-features 'nix-command flakes' build path:.#ruby -o result-ruby
nix --extra-experimental-features 'nix-command flakes' build path:.#rails -o result-rails
docker load -i result-base
docker load -i result-ruby
docker load -i result-rails
docker run --rm nix-based-container-image-sample:latest curl -fsSI https://example.com
docker run --rm nix-based-container-image-sample:ruby ruby -e 'puts RUBY_VERSION'
docker run --rm nix-based-container-image-sample:ruby gem --version
docker run --rm nix-based-container-image-sample:rails rails --version
docker run --rm nix-based-container-image-sample:rails ruby -rrails -e 'puts Rails.version'
```

## SBOM と脆弱性チェック

Syft がイメージの `/nix/store` からパッケージを検出し、Grype がその SBOM を脆弱性データベースと照合します。ツールは Nix の開発シェルから実行します。

```sh
nix --extra-experimental-features 'nix-command flakes' develop path:.
for tag in latest ruby rails; do
  report_dir="reports/$tag"
  mkdir -p "$report_dir"
  syft "docker:nix-based-container-image-sample:$tag" \
    -o "syft-json=$report_dir/sbom.syft.json" \
    -o "spdx-json=$report_dir/sbom.spdx.json"
  grype "sbom:$report_dir/sbom.syft.json" -o json > "$report_dir/vulnerabilities.json"
done
```

`jq` があれば、LT で Ruby イメージに追加された Nix パッケージを比較し、検出された項目の深刻度と修正バージョンを表示できます。

```sh
jq -rs 'map([.artifacts[] | select(.type == "nix") | "\(.name)@\(.version)"] | unique) | .[1] - .[0] | .[]' \
  reports/latest/sbom.syft.json reports/ruby/sbom.syft.json
jq -r '.matches[] | [.artifact.name, .artifact.version, .vulnerability.id, .vulnerability.severity, (.vulnerability.fix.versions | join(","))] | @tsv' \
  reports/ruby/vulnerabilities.json
```

検出結果はスキャン時点のデータベースとパッケージの照合範囲に依存します。Nixpkgs が個別に適用した修正は、上流のバージョン情報だけでは判定できない場合があります。[Anchore の Nix 対応](https://oss.anchore.com/docs/capabilities/nix/)

## GHCR への公開

GitHub Actions は3つのイメージをビルド・実行し、SBOM と脆弱性レポートを **image-reports** 内の `latest/`、`ruby/`、`rails/` に保存してから GHCR に push します。LT 用に、スキャンが正常に完了すれば検出件数にかかわらず公開します。追加のシークレットは不要です。

| Git への push | ベース | Ruby | Rails |
| --- | --- | --- | --- |
| `main`（最新版） | `base`、`latest` | `ruby` | `rails` |
| `v0.1.0`（リリース例） | `base-0.1.0` | `ruby-0.1.0` | `rails-0.1.0` |

リリース番号はこのリポジトリのバージョンです。公開済みのリリースタグは付け替えず、変更は新しいバージョンで公開します。

```sh
git tag v0.1.0
git push origin v0.1.0
```

初回公開後、LT の参加者が認証なしで実行できるよう、GitHub Packages のパッケージ設定で可視性を **Public** に変更します。

```sh
docker run --rm -it --platform linux/amd64 ghcr.io/nezymaky/nix-based-container-image-sample:base
docker run --rm --platform linux/amd64 ghcr.io/nezymaky/nix-based-container-image-sample:ruby ruby --version
docker run --rm --platform linux/amd64 ghcr.io/nezymaky/nix-based-container-image-sample:rails-0.1.0 rails --version
```

別のリポジトリを使う場合は、コマンド内の所有者名とリポジトリ名を小文字で置き換えてください。
