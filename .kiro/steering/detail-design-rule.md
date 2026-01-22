# 詳細設計書 共通ガイドライン

このステアリングファイルは、「機能ごとの詳細設計書」を作成するときに必ず含めるべき内容を定義します。  
対象機能（例：ユーザー一覧取得 API など）の基本設計書は `spec/basic-design` 配下に格納されている前提です。

- 詳細設計書一覧
  - クラス図（１ファイルにまとめること）
  - シーケンス図（１ファイルにまとめること）
  - 処理詳細仕様（機能ごとに作成すること）

## 1. クラス図

対象コンテキスト（対象機能に関わるクラス）のクラス図を作成してください。

- ドメイン層、アプリケーション層、インフラ層（永続化層）それぞれで必要なクラス / インタフェースを洗い出すこと
- 次の情報を明確にすること
  - **クラス名**
  - **主要な属性（フィールド）**
  - **主要なメソッド**
  - **クラス間の関係**
    - 依存
    - 集約 / 合成
    - 継承 / 実装（抽象クラス・インタフェース）

- 表現はテキストベース（Markdown）で良いが、可能な場合は **Mermaid の `classDiagram`** 形式を用いること  
  （例）

  ```mermaid
  classDiagram
      class UserController {
        +getUsers()
      }

      class UserApplicationService {
        +getUserList(): List<UserDto>
      }

      class UserRepository {
        +findAll(): List<User>
      }

      UserController --> UserApplicationService
      UserApplicationService --> UserRepository
````

## 2. シーケンス図

クライアントから HTTP API が呼び出されてレスポンスが返るまでのシーケンスを設計してください。

* 次のレイヤが識別できること

  * Controller / Handler
  * Application Service
  * Domain（必要な場合）
  * Repository
  * DB などの永続化レイヤ
* 少なくとも以下を含めること

  * **主要な正常系フロー** 1 本
  * 必要であれば **0 件返却時のパターン** も含めること
* **Mermaid の `sequenceDiagram`** 形式で表現すること
  （例）

  ```mermaid
  sequenceDiagram
      participant C as Client
      participant Ctrl as UserController
      participant App as UserApplicationService
      participant Repo as UserRepository
      participant DB as users table

      C->>Ctrl: GET /user
      Ctrl->>App: getUserList()
      App->>Repo: findAll()
      Repo->>DB: SELECT * FROM users
      DB-->>Repo: List<User>
      Repo-->>App: List<User>
      App-->>Ctrl: List<UserDto>
      Ctrl-->>C: 200 OK + ユーザー一覧(JSON)
  ```

## 3. 処理詳細仕様

基本設計書に記載された「処理フロー」を、**実装可能なレベル**まで詳細化してください。

### 3.1 粒度の目安

少なくとも次の観点を具体化してください。

* **どの層がどの責務を持つか**

  * Controller / Handler
  * Application Service
  * Domain Service / Entity
  * Infrastructure（Repository / 外部 API クライアントなど）
* **どのクラス・どのメソッドで何を行うか**

  * 入力パラメータ
  * 出力（戻り値）
  * バリデーション
  * 変換処理（Entity → DTO など）
* **例外やエラー時の挙動**

  * 本機能で明示的な業務エラーがない場合でも、

    * DB アクセス異常時にどう扱うか
    * 想定外エラー時のログ出力・エラーレスポンス方針
      などがあれば補足すること

### 3.2 推奨フォーマット（テーブル）

可能であれば、次のようなテーブル形式で処理詳細仕様を整理してください。

| 処理ステップID | 層 (Layer)      | クラス名 / メソッド名                         | 入力           | 出力            | 詳細な処理内容                                                             |
| -------- | -------------- | ------------------------------------ | ------------ | ------------- | ------------------------------------------------------------------- |
| STEP-001 | Controller     | UserController.getUsers()            | HTTP Request | HTTP Response | リクエストを受信し、アプリケーションサービスの `getUserList()` を呼び出す。例外発生時は共通エラーハンドラに委譲する。 |
| STEP-002 | Application    | UserApplicationService.getUserList() | なし           | List<UserDto> | UserRepository からユーザー一覧を取得し、ドメインモデルから DTO へ変換する。0 件の場合は空リストを返す。     |
| STEP-003 | Infrastructure | UserRepository.findAll()             | なし           | List<User>    | users テーブルに対して `SELECT * FROM users` を実行し、結果行を User エンティティにマッピングする。 |

必要に応じて、処理ステップを増やしたり、トランザクション境界やロギング処理の仕様も追記してください。