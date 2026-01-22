## このドキュメントについて

* Kiro や各種 AI ツールが本リポジトリのコンテキストを理解しやすくするためのガイドです。
* レビュー時は、ここで示す技術選定・設計方針・モジュール構成を前提にしてください。

## API概要

**Backend API** は、業務ドメインの CRUD/検索/集計を提供する **REST/JSON API** です。

* **API 仕様公開**: OpenAPI 3（`springdoc-openapi`）で自動公開
* **応答形式**: `application/json`（原則 UTF-8）
* **バージョニング**: URL で管理（例：`/api/v1/...`）。後方互換を壊す変更は `v2` を新設

### 主な機能（例）

* **ドメインA**: 作成・取得・更新・削除・条件検索・ページング
* **ドメインB**: 集計、CSV エクスポート（同期/非同期ジョブ）
* **管理系**: ヘルスチェック、メタ情報、監査ログ取得

## 技術スタック概要

* **言語**: Java 21（LTS 想定）
* **フレームワーク**: Spring Boot 3.x
* **HTTP/JSON**: Spring MVC（または WebFlux は採用しない）+ Jackson
* **永続化**: MyBatis 3（XML マッパー中心、TypeHandler で型変換）
* **DB**: PostgreSQL / Amazon Aurora PostgreSQL（JDBC + HikariCP）
* **バリデーション**: Bean Validation（Jakarta Validation, Hibernate Validator）
* **ドキュメント**: springdoc-openapi-ui（`/swagger-ui.html`）
* **ビルド**: Maven or Gradle
* **設定管理**: `application.yml`（`application-{profile}.yml` で環境分離）
* **ログ**: SLF4J + Logback（JSON ログは必要に応じて）
* **テスト**: JUnit 5 + Mockito + AssertJ + Testcontainers（DB 統合テスト）

## モジュール構成と役割

### プロジェクト構成の選択肢

プロジェクト構成は以下の3つの方針から選択します（**推奨は方針2または3**）：

1. **すべてをひとつのプロジェクトにする**: 小規模・プロトタイプ向け（本番環境では非推奨）
2. **すべてを別のプロジェクトにする**: ドメインレイヤーの再利用を考慮した構成
3. **アプリケーションとドメインを同じプロジェクトにする**: アクセス制御を重視した構成（**推奨**）

### 推奨構成（シングルモジュール + レイヤードパッケージ構成）

```
project-root/
├─ pom.xml or build.gradle, settings.gradle
└─ src/
   ├─ main/
   │  ├─ java/
   │  │  └─ com/example/
   │  │     ├─ Application.java               # 起動クラス
   │  │     ├─ config/                        # 設定（CORS, Jackson, Swagger など）
   │  │     ├─ controller/                    # RESTコントローラ（入出力DTOのみ）
   │  │     ├─ service/                       # アプリケーション/ドメインサービス
   │  │     ├─ domain/
   │  │     │  ├─ model/                      # エンティティ/値オブジェクト
   │  │     │  └─ repository/                 # ドメイン側リポジトリIF
   │  │     ├─ infrastructure/
   │  │     │  ├─ mybatis/                    # MyBatis実装（Mapper, XML, TypeHandler）
   │  │     │  └─ external/                   # 外部APIクライアント等
   │  │     ├─ dto/                           # リクエスト/レスポンスDTO
   │  │     ├─ exception/                     # 共通例外/ハンドラ（ProblemDetail など）
   │  │     └─ util/                          # 共通ユーティリティ（最小限）
   │  └─ resources/
   │     ├─ application.yml
   │     └─ mybatis/
   │        └─ mapper/                        # *.xml
   └─ test/
      └─ java/
         └─ com/example/todo/
            ├─ controller/...
            ├─ service/...
            └─ infrastructure/...
```

**この構成を選択する理由**:

* **シングルモジュール**: 小〜中規模プロジェクトで管理が容易、ビルド・デプロイがシンプル
* **パッケージによるレイヤー分離**: `controller`, `service`, `domain`, `infrastructure` で明確に責務を分離
* **依存方向の制御**: パッケージ構成により、上位層から下位層への依存を可視化
* **ドメイン駆動設計の実践**: `domain/model` と `domain/repository` で集約とリポジトリIFを明確に分離
* **テスタビリティ**: 各層ごとにテストディレクトリを分け、適切なテスト戦略を適用可能

### 各レイヤーの役割と依存関係

本プロジェクトはレイヤードアーキテクチャを採用し、**Presentation（プレゼンテーション層）**、**Application（アプリケーション層）**、**Domain（ドメイン層）**、**Infrastructure（インフラストラクチャ層）** の4つの層で構成されます。

**依存の方向は上位層から下位層への一方向**とし、逆方向の依存は禁止します。ただし、Domain層からInfrastructure層への依存は**インターフェース（抽象）を介して依存性を逆転**させることで、ドメイン層の純粋性を保ちます。

```mermaid
graph TB
    subgraph "レイヤードアーキテクチャ"
        Presentation[Presentation層<br/>controller/, dto/, exception/]
        Application[Application層<br/>service/]
        Domain[Domain層<br/>domain/model/, domain/repository/]
        Infrastructure[Infrastructure層<br/>infrastructure/mybatis/, infrastructure/external/]
    end
    
    Presentation -->|依存| Application
    Application -->|依存| Domain
    Infrastructure -.->|実装| Domain
    
    style Domain fill:#e1f5ff,stroke:#0066cc,stroke-width:3px
    style Presentation fill:#fff4e1,stroke:#ff9800
    style Application fill:#f3e5f5,stroke:#9c27b0
    style Infrastructure fill:#e8f5e9,stroke:#4caf50
```

**依存関係の原則**:

* 依存の方向は **上から下へ** のみ
* 上位層は下位層に依存可能
* 下位層は上位層に依存不可（逆方向の直接依存は禁止）
* Domain 層から Infrastructure 層への依存は **抽象（インターフェース）** を介す
* Infrastructure 層は Domain 層のインターフェースを実装（依存性逆転の原則）

**依存性逆転の原則**: Domain層はリポジトリやファクトリの**インターフェースのみ定義**し、Infrastructure層がその具象実装を提供します。これにより、ドメイン層は技術的詳細に依存せず、純粋なビジネスロジックに集中できます。

#### 1. Presentation層（プレゼンテーション層）

* **責務**: 
  * ユーザーインターフェースとアプリケーションを結びつける
  * HTTPリクエスト/レスポンスの変換
  * 入力の解釈と表示、入力検証
  * DTOへの変換・HTTPステータスの決定
  * エラーハンドリング
* **主な構成要素**: 
  * RESTコントローラ（`@RestController`）
  * リクエスト/レスポンスDTO
  * 例外ハンドラ（`@ControllerAdvice`）
  * OpenAPI設定
* **依存**: Applicationに依存、Domain/Infrastructureへは直接依存しない
* **配置**: `controller/`, `dto/`, `exception/`
* **禁止事項**: 
  * ビジネスロジックの記述
  * ドメインオブジェクトの直接返却（必ずDTOに変換）
  * Application層を経由しないDomain/Infrastructure層への直接アクセス

#### 2. Application層（アプリケーション層）

* **責務**: 
  * ユースケースの調停・進行管理
  * トランザクション境界の制御
  * ドメインオブジェクトの取りまとめ
  * ドメインサービスの呼び出し
* **主な構成要素**: 
  * アプリケーションサービス（`@Service` + `@Transactional`）
  * コマンドオブジェクト（入力データ）
  * 結果オブジェクト（出力データ）
  * データ転送用のDTO
* **依存**: Domainに依存
* **配置**: `service/`
* **パッケージ構成例**:
  ```
  service/
  └── user/
      ├── UserApplicationService
      ├── UserGetCommand
      ├── UserCreateCommand
      ├── UserGetResult
      └── UserData

  ```
* **禁止事項**: 
  * ビジネスルールやドメインロジックの直接記述
  * 技術的詳細（SQL、外部API呼び出し等）の直接実装
* **注意点**: 
  * ドメインのルールはドメイン層に委譲する
  * 複数のドメインオブジェクトを協調させる進行役に徹する

#### 3. Domain層（ドメイン層）

* **責務**: 
  * ビジネスルールの表現
  * ドメイン知識のカプセル化
  * 問題解決に必要な知識の集約
* **主な構成要素**: 
  * エンティティ（集約ルート）
  * 値オブジェクト
  * ドメインサービス
  * リポジトリ・ファクトリのインターフェース
  * 仕様（Specification）
  * ドメイン例外
* **技術的依存**: なし（純粋なJavaコード、フレームワーク非依存）
* **配置**: `domain/model/`, `domain/repository/`
* **パッケージ構成例**:
  ```
  domain/
  ├── model/
  │   ├── user/
  │   │   ├── User (集約ルート)
  │   │   ├── UserId (値オブジェクト)
  │   │   ├── UserName (値オブジェクト)
  │   │   └── UserSpecification (仕様)
  │   └── shared/
  │       └── ISpecification (共通仕様IF)
  ├── repository/
  │   ├── IUserRepository (リポジトリIF)
  │   └── IUserFactory (ファクトリIF)
  └── service/
      └── UserService (ドメインサービス)
  ```
* **重要性**: 
  * **もっとも重要な層**
  * すべてのビジネスロジックはこの層に集中させる
  * 他の層からの隔離を徹底する

**重要な設計原則**:

* エンティティや値オブジェクトのメソッドは**パッケージプライベート**（修飾子なし）とし、Application層のみから呼び出し可能にする
* リポジトリ・ファクトリは対象となるドメインオブジェクトと**同じパッケージ**に配置（属性ではなく意味的なまとまりで分類）
* パッケージ名は小文字単数形（`user`）または複数形（`users`）で統一

#### 4. Infrastructure層（インフラストラクチャ層）

* **責務**: 
  * 技術的基盤へのアクセス提供
  * Domain層のインターフェース実装
  * 外部システムとの統合
* **主な構成要素**: 
  * MyBatisマッパー（XML/Interface）
  * リポジトリ実装（`@Repository`）
  * ファクトリ実装
  * 外部APIクライアント
  * メール送信・S3操作等の技術的機能
* **配置**: `infrastructure/mybatis/`, `infrastructure/external/`
* **パッケージ構成例**:
  ```
  infrastructure/
  ├── mybatis/
  │   ├── mapper/              # Mapper Interface
  │   │   └── UserMapper.java
  │   ├── repository/          # リポジトリ実装
  │   │   └── MyBatisUserRepository.java
  │   └── typehandler/         # TypeHandler
  │       └── UserIdTypeHandler.java
  └── external/                # 外部連携
      └── EmailClient.java
  ```
* **実装方針**: 
  * Domain層のインターフェースに対する具象実装を提供
  * 技術的詳細を隠蔽し、Domain層からは抽象を通してのみアクセス
  * テスト用のInMemory実装も同様にInfrastructure層に配置

#### 5. Common（共通ユーティリティ）

* **役割**: 共通ユーティリティ、エラーコード、共通例外、型（Result型、Pagination型）
* **配置**: `util/`, `exception/`（共通部分のみ）
* **制約**: 全層から参照可能だが、依存は最小限に抑える
* **注意**: ビジネスロジックは含めない（技術的な共通機能のみ）

### パッケージ分けの原則

* **意味的なまとまり優先**: 属性（Factory, Repository等）ではなく、関連するドメインオブジェクトごとにまとめる
* **凝集度を高める**: Userに関連するすべて（Entity, VO, Repository, Factory, Specification）を近くに配置
* **依存の方向**: 上位層は下位層に依存、下位層は上位層を知らない（依存性逆転の原則を適用）
* **パッケージ命名**: ドメイン概念を表す名前を使用（技術用語ではなくビジネス用語を優先）

## アーキテクチャ指針

### DDDとアーキテクチャの関係

**アーキテクチャの目的**: ドメインオブジェクトが渦巻く層を隔離し、ソフトウェア特有の事情からドメインオブジェクトを防衛すること

**重要な原則**:

* アーキテクチャは手段であり、目的ではない
* DDDにとって重要なのは「ドメインが隔離されること」
* ビジネスロジックは必ずドメイン層に配置し、UI（プレゼンテーション層）には記述しない
* 「利口なUI（Smart UI）」を避け、UIはシンプルに保つ（責務は入力と表示のみ）

### レイヤードアーキテクチャの採用

本プロジェクトは **レイヤードアーキテクチャ** を基本とし、必要に応じて **ヘキサゴナル** や **クリーン** アーキテクチャの概念を取り入れます。


### トランザクション管理

* アプリケーションサービスのメソッド単位で `@Transactional` を付与
* 読み取り専用の操作は `@Transactional(readOnly = true)` を明示
* トランザクション境界は短く保つ（巨大トランザクションを避ける）
* **N+1問題**: MyBatis の JOIN や一括取得で解決（遅延ロードに頼らない）

### 依存性注入

* Spring の **コンストラクタインジェクション** を原則（`@Autowired` フィールド注入は禁止）
* 設定クラスは `@Configuration`、Bean 定義は `@Bean` を使用
* MyBatis マッパーは `@MapperScan` で自動登録
* テストでのモック化を容易にするため、基本的にインターフェースを介した依存を推奨

### アンチパターンの回避

**利口なUI（Smart UI）の禁止**:

* ビジネスロジックを UI（コントローラ）に記述しない
* 計算・判定・変換などのロジックは必ずドメイン層またはアプリケーション層に配置
* UI の責務は「入力の解釈」と「表示のための整形」のみ

**その他のアンチパターン**:

* Controller から Infrastructure への直接アクセス（Application 層を経由する）
* Entity をそのまま HTTP レスポンスで返却（必ず DTO に変換）
* ドメインロジックの Application 層への漏出
* トランザクションスクリプト化（手続き的なコードの羅列）

## API 設計ガイド

### リソース設計

* **パス命名**: 複数形、スネークは使わずケバブやキャメルは使わない（例：`/api/v1/users`）。
* **HTTP メソッド**: `GET` 取得、`POST` 生成、`PUT` 全置換、`PATCH` 部分更新、`DELETE` 削除。
* **ステータス**: 201（作成）、204（成功・応答なし）、400/401/403/404/409/422/500 を適切に実装。
* **検索**: `GET /resource?query=...&page=1&size=50&sort=field,asc`。複合ソートはカンマ区切りで複数指定可。

### リクエスト/レスポンス

* **DTO** を使用（Entity をそのまま返さない）。
* **ページング応答**（例）：

  ```json
  {
    "content": [/* items */],
    "page": 1,
    "size": 50,
    "totalElements": 1234,
    "totalPages": 25,
    "sort": ["field,asc"]
  }
  ```
* **エラー形式**: Spring Boot 3 の `ProblemDetail` をベースに統一（title/type/status/detail/instance + 拡張フィールド）。
* **日時**: ISO-8601（UTC）で返す。タイムゾーンを跨ぐ仕様ならヘッダ/アプリ設定で方針を固定。
* **数値**: 金額/小数は桁と丸め規則を明示（サーバ側で丸め・表示はクライアント）。

### バリデーション

* **Jakarta Validation**（`@NotNull`, `@Size`, `@Pattern`, `@Email`, `@Positive` 等）。
* コントローラ引数に `@Valid`。検証失敗はグローバル例外ハンドラで ProblemDetail へ整形。

## データ層（MyBatis / DB）

### MyBatis の原則

* **XML マッパー中心**（SQL 可視化・変更容易性）。`Mapper Interface` は **XML を参照**。
* **ID 命名**: `SelectUserById`, `InsertUser`, `UpdateUser`, `DeleteUser` 等の動詞先頭。
* **DTO ↔ エンティティ**: `resultMap` で明示。ネストは `association/collection` を使用。
* **動的 SQL**: `<where>`, `<set>`, `<trim>`, `<foreach>`。分岐複雑化は避け、クエリを分割。
* **パラメータ**: 1 メソッド 1 引数原則（複数はコマンド/条件オブジェクト化）。
* **型変換**: 乱用せず、共通は `TypeHandler` に切り出し。

### パフォーマンス・整合性

* インデックス設計を DDL で管理。検索パラメータと対応。
* ページングは **キーセット** 優先（可能なら）／オフセットは上限を設定。
* 更新系は **影響行数** を必ず検査。楽観ロック（`version`）導入を検討。

## 非同期/バッチ（必要に応じて）

* 短時間の非同期処理は `@Async`（スレッドプール設定必須）。
* 長時間/定期は Spring Batch or Scheduler。実行結果は監査ログ・メトリクスに記録。

## 分析・ログ

* **SLF4J** でパラメトリックロギング：`log.info("orderId={} ...", orderId)`。
* **構造化ログ**（必要に応じて JSON）。相関 ID（`X-Correlation-Id`）を MDC で伝播。
* 入出力の **完全なボディログは禁止**（PII/秘密情報対策）。必要時はマスキング。

## テスト戦略

### 単体テスト（JUnit 5）

#### テストの方針

* **ドメイン層**: 純粋な単体テスト（依存なし、モック不要）
* **アプリケーション層**: リポジトリ・ドメインサービスをモック化
* **プレゼンテーション層**: アプリケーションサービスをモック化、MockMvc使用

#### モック・スタブの使い分け

**モック化する対象**:

* **リポジトリ（IUserRepository等）**: データストアへのアクセスを伴うため、Mockitoでモック化
* **外部サービス**: 外部APIクライアント、メール送信、S3操作等は必ずモック化
* **ドメインサービス**: アプリケーションサービスのテストでモック化（複雑なビジネスルールの実行を避ける）
* **時刻依存**: `Clock`や`Instant.now()`は固定値を返すスタブに置き換え

**モック化しない対象**:

* **値オブジェクト**: 実インスタンスを生成（軽量で副作用なし）
* **エンティティ**: 実インスタンスを生成（ドメインロジックの検証が目的）
* **コマンド/結果オブジェクト**: 実インスタンスを生成
* **DTO**: 実インスタンスを生成

**スタブの使用場面**:

* テストデータの返却のみが目的の場合は`when(...).thenReturn(...)`でスタブ化
* メソッド呼び出しの検証が必要な場合は`verify(...)`でモックとして使用

#### テスト単位の分け方

**1. ドメイン層のテスト**

* **テスト単位**: エンティティ・値オブジェクト単位
* **テストケース分割**: メソッド単位 × 正常系・異常系・境界値
* **例**:
  ```
  UserTest
  ├── constructor_WithValidValues_ShouldCreateUser()
  ├── constructor_WithNullUserId_ShouldThrowException()
  ├── changeName_WithValidName_ShouldUpdateName()
  ├── changeName_WithNull_ShouldThrowException()
  ├── upgrade_ToPremium_ShouldUpdateMembershipLevel()
  └── isPremium_WhenPremiumMember_ShouldReturnTrue()
  
  UserNameTest
  ├── constructor_With3Characters_ShouldCreateUserName()
  ├── constructor_With20Characters_ShouldCreateUserName()
  ├── constructor_With2Characters_ShouldThrowException()
  ├── constructor_With21Characters_ShouldThrowException()
  └── constructor_WithNull_ShouldThrowException()
  ```

**2. ドメインサービスのテスト**

* **テスト単位**: ドメインサービス単位
* **テストケース分割**: メソッド単位 × ビジネスルールのパターン
* **モック対象**: リポジトリのみ
* **例**:
  ```
  UserServiceTest
  ├── exists_WhenUserWithSameNameExists_ShouldReturnTrue()
  ├── exists_WhenUserWithSameNameDoesNotExist_ShouldReturnFalse()
  └── exists_WhenRepositoryReturnsNull_ShouldReturnFalse()
  ```

**3. アプリケーション層のテスト**

* **テスト単位**: アプリケーションサービスのメソッド単位
* **テストケース分割**: ユースケース単位 × 正常系・異常系
* **モック対象**: リポジトリ、ドメインサービス、ファクトリ、外部サービス
* **検証項目**:
  * リポジトリの呼び出し順序と引数
  * ドメインサービスの呼び出し
  * トランザクション境界（`@Transactional`のテストは統合テストで実施）
  * 例外のスロー
* **例**:
  ```
  UserApplicationServiceTest
  ├── register_WithValidCommand_ShouldRegisterUser()
  ├── register_WithDuplicateUserName_ShouldThrowException()
  ├── register_ShouldCallFactory_ToCreateUser()
  ├── register_ShouldCallRepository_ToSaveUser()
  ├── get_WithExistingUserId_ShouldReturnUser()
  ├── get_WithNonExistingUserId_ShouldThrowException()
  ├── update_WithValidCommand_ShouldUpdateUserName()
  ├── update_ShouldCheckDuplication_AfterUpdate()
  ├── update_WithNonExistingUserId_ShouldThrowException()
  ├── delete_WithExistingUserId_ShouldDeleteUser()
  └── delete_WithNonExistingUserId_ShouldNotThrowException()
  ```

**4. プレゼンテーション層のテスト**

* **テスト単位**: コントローラのエンドポイント単位
* **テストケース分割**: HTTPメソッド × パス × ステータスコード
* **モック対象**: アプリケーションサービスのみ
* **検証項目**:
  * HTTPステータスコード
  * レスポンスボディの構造と値
  * バリデーションエラーのハンドリング
  * 例外のハンドリング（ProblemDetailへの変換）
* **例**:
  ```
  UserControllerTest
  ├── post_WithValidRequest_ShouldReturn201()
  ├── post_WithValidationError_ShouldReturn400()
  ├── post_WithDuplicateError_ShouldReturn409()
  ├── get_WithExistingUserId_ShouldReturn200()
  ├── get_WithNonExistingUserId_ShouldReturn404()
  ├── put_WithValidRequest_ShouldReturn204()
  ├── put_WithValidationError_ShouldReturn400()
  └── delete_WithExistingUserId_ShouldReturn204()
  ```

#### テストコードの原則

* **Given-When-Then**: テストコードは3段階で構造化
  ```java
  @Test
  void register_ユーザーを登録できる() {
    // Given: テストデータの準備
    UserRegisterCommand command = new UserRegisterCommand("testuser");
    User user = new User(new UserId("123"), new UserName("testuser"));
    when(userFactory.create(any())).thenReturn(user);
    when(userService.exists(any())).thenReturn(false);
    
    // When: テスト対象メソッドの実行
    UserRegisterResult result = service.register(command);
    
    // Then: 結果の検証
    assertThat(result.getCreatedUserId()).isEqualTo("123");
    verify(userRepository).save(user);
  }
  ```

* **テストメソッド命名**: `メソッド名_条件_期待結果()` の形式（日本語可）
* **1テスト1検証**: 1つのテストで1つの観点のみを検証（複数のassertは許容）
* **テストデータ**: テストごとに独立したデータを用意（共有フィールドは避ける）
* **マジックナンバー回避**: テストデータは意味のある定数やファクトリメソッドで生成

#### 検証観点

* **正常系**: 期待通りの動作をするか
* **異常系**: 不正な入力で適切な例外がスローされるか
* **境界値**: 最小値・最大値・空・nullでの動作
* **同時実行/順序**: 複数のオブジェクトが関与する場合の順序依存
* **丸め/時刻依存**: 計算結果の精度、日時に依存する処理の再現性

#### テストツール

* **JUnit 5**: テストフレームワーク（`@Test`, `@BeforeEach`, `@ParameterizedTest`等）
* **Mockito**: モック/スタブ作成（`mock()`, `when()`, `verify()`等）
* **AssertJ**: アサーション（`assertThat()`, `isEqualTo()`, `hasSize()`等）
* **MockMvc**: コントローラのHTTPテスト（`@WebMvcTest`と組み合わせ）

### リポジトリ/統合テスト

* **Testcontainers** で実 DB（PostgreSQL）を起動し、MyBatis マッパーを結合検証。
* Flyway をテスト開始時に適用。
* コントローラは `@SpringBootTest` + `MockMvc` で API レベルの契約を検証。

### カバレッジ/品質

* 重要分岐は網羅。回帰を防ぐために **バグ再現テスト** を追加。
* 静的解析（Checkstyle/SpotBugs/PMD）を CI に組み込み、ビルド失敗基準を設定。

## ビルド構成

### プロファイル

* **dev**: ローカル開発用（詳細ログ、有効な Swagger UI、H2/Testcontainers OK）
* **stg**: ステージング（本番相当設定 + ダミー外部連携）
* **prod**: 本番（最適化・セキュリティ強化・詳細ログ抑制）

## アンチパターン

* **アクティブレコード的 Entity**（永続化知識を持つ）
* **Controller から infra 直呼び**（app/domain を飛び越え）
* **肥大化した DTO/巨大リクエスト**（分割・ページング）
* **条件分岐だらけの MyBatis XML**（SQL 分割、ビュー/マテビュー検討）
* **巨大取引（トランザクション）**（境界を短く、メソッドを粒度良く分割）
