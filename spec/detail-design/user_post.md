# 処理詳細仕様：ユーザー登録

## 基本情報

| 項目 | 内容 |
|------|------|
| API | POST /user |
| 機能名 | ユーザー登録 |
| 概要 | 新規ユーザーを登録する |
| トランザクション | 更新系（@Transactional） |

## 処理詳細

| 処理ステップID | 層 (Layer) | クラス名 / メソッド名 | 入力 | 出力 | 詳細な処理内容 |
|------------|------------|---------------------|------|------|--------------|
| STEP-001 | Controller | UserController.createUser(UserCreateRequest) | HTTP Request<br/>リクエストボディ: UserCreateRequest | ResponseEntity<UserCreateResponse> | HTTPリクエストを受信し、リクエストボディをUserCreateRequestにバインドする。`@Valid` によりバリデーションを実行する。バリデーションエラーがある場合はMethodArgumentNotValidExceptionがスローされる。正常な場合、UserRegisterCommandを生成し、アプリケーションサービスの `register()` を呼び出す。 |
| STEP-002 | Controller | UserController（バリデーション） | UserCreateRequest | - | Bean Validationによる入力検証を実行する。userName が3文字以上20文字以下であることを検証する。違反がある場合はMethodArgumentNotValidExceptionをスローする。 |
| STEP-003 | Controller | UserController（変換処理） | UserCreateRequest | UserRegisterCommand | UserCreateRequestをUserRegisterCommandに変換する。userNameをそのまま設定する。 |
| STEP-004 | Application | UserApplicationService.register(UserRegisterCommand) | UserRegisterCommand | UserRegisterResult | トランザクションを開始する（@Transactional）。コマンドからuserNameを取得し、String → UserName変換を行う。ファクトリを使用してUserエンティティを生成する。ドメインサービスで重複チェックを行う。重複がある場合はUserAlreadyExistsExceptionをスローする。重複がない場合、リポジトリに保存する。生成されたUserIdを文字列に変換してUserRegisterResultを返却する。トランザクションをコミットする。 |
| STEP-005 | Application | UserApplicationService（変換処理） | String userName | UserName | String形式のuserNameをUserName値オブジェクトに変換する。`new UserName(userName)` を実行する。UserNameのコンストラクタ内で文字数検証が行われる。 |
| STEP-006 | Domain | IUserFactory.create(UserName) | UserName | User | UUIDを生成してUserIdを作成する。UserName、デフォルトのUserType（NORMAL）を使用してUserエンティティを生成する。生成したUserを返却する。 |
| STEP-007 | Domain | UserService.exists(UserName) | UserName | boolean | リポジトリの `findByName()` を呼び出し、同名のユーザーが存在するか確認する。Optional<User>が空でない場合はtrue、空の場合はfalseを返す。 |
| STEP-008 | Infrastructure | MyBatisUserRepository.findByName(UserName) | UserName | Optional<User> | UserNameから文字列を取り出し、UserMapperの `selectByName()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。結果が存在しない場合はOptional.empty()を返す。 |
| STEP-009 | Infrastructure | UserMapper.selectByName(String name) | String name | UserRecord | users テーブルに対して `SELECT id, name, type FROM users WHERE name = ?` を実行し、結果行をUserRecordにマッピングする。結果が存在しない場合はnullを返す。 |
| STEP-010 | Application | UserApplicationService（重複チェック） | boolean exists | - | existsがtrueの場合、UserAlreadyExistsExceptionをスローする。falseの場合は次のステップに進む。 |
| STEP-011 | Infrastructure | MyBatisUserRepository.save(User) | User | void | UserエンティティをUserRecordに変換する。UserMapperの `merge()` を呼び出し、データベースに保存する。MERGEステートメントにより、存在しない場合はINSERT、存在する場合はUPDATEを実行する。 |
| STEP-012 | Infrastructure | UserMapper.merge(UserRecord) | UserRecord | void | users テーブルに対して `MERGE INTO users (id, name, type) VALUES (?, ?, ?)` を実行する。影響行数が0の場合は例外をスローする。 |
| STEP-013 | Infrastructure | MyBatisUserRepository（変換処理） | User | UserRecord | UserエンティティをUserRecordに変換する。UserId、UserName、UserTypeから文字列・整数を取り出す。 |
| STEP-014 | Application | UserApplicationService（結果生成） | User | UserRegisterResult | UserのUserIdを文字列に変換し、UserRegisterResultに設定して返却する。 |
| STEP-015 | Controller | UserController（変換処理） | UserRegisterResult | UserCreateResponse | UserRegisterResultをUserCreateResponseに変換する。createdUserIdをそのまま設定する。 |
| STEP-016 | Controller | UserController（レスポンス生成） | UserCreateResponse | ResponseEntity<UserCreateResponse> | HTTPステータス200とUserCreateResponseを含むResponseEntityを生成して返却する。 |

## 入出力詳細

### 入力

#### リクエストボディ（UserCreateRequest）

```json
{
  "userName": "testuser"
}
```

| フィールド名 | 型 | 必須 | バリデーション | 説明 |
|------------|-----|------|--------------|------|
| userName | String | ○ | @NotNull<br/>@Size(min=3, max=20) | ユーザー名（3文字以上20文字以下） |

### 出力

#### 正常系（200 OK）

```json
{
  "createdUserId": "550e8400-e29b-41d4-a716-446655440000"
}
```

#### エラー系（400 Bad Request - バリデーションエラー）

```json
{
  "type": "about:blank",
  "title": "Bad Request",
  "status": 400,
  "detail": "Validation failed",
  "instance": "/user",
  "errors": [
    {
      "field": "userName",
      "message": "size must be between 3 and 20"
    }
  ]
}
```

#### エラー系（409 Conflict - ユーザー重複）

```json
{
  "type": "about:blank",
  "title": "User Already Exists",
  "status": 409,
  "detail": "User with name 'testuser' already exists",
  "instance": "/user"
}
```

## データベースアクセス

### 重複チェックSQL

```sql
SELECT id, name, type 
FROM users 
WHERE name = ?
```

### 登録SQL（MERGE）

```sql
MERGE INTO users (id, name, type) 
KEY (id)
VALUES (?, ?, ?)
```

または（PostgreSQLの場合）

```sql
INSERT INTO users (id, name, type) 
VALUES (?, ?, ?)
ON CONFLICT (id) DO UPDATE 
SET name = EXCLUDED.name, type = EXCLUDED.type
```

### 使用テーブル

| テーブル名 | 操作 | 説明 |
|-----------|------|------|
| users | SELECT | 重複チェック（name検索） |
| users | INSERT | ユーザー登録 |

### 使用カラム

| カラム名 | 型 | 説明 |
|---------|-----|------|
| id | VARCHAR | ユーザーID（UUID形式、主キー） |
| name | VARCHAR | ユーザー名（ユニーク制約） |
| type | INTEGER | ユーザー種別（0: NORMAL, 1: PREMIUM） |

### インデックス

| インデックス名 | カラム | 種類 |
|--------------|--------|------|
| PRIMARY KEY | id | 主キー |
| UNIQUE INDEX | name | ユニーク制約 |

## エラーハンドリング

### 想定されるエラー

| エラー種別 | 条件 | HTTPステータス | 例外クラス |
|-----------|------|---------------|-----------|
| バリデーションエラー | userNameが3文字未満または20文字超過 | 400 | MethodArgumentNotValidException |
| ユーザー重複 | 同名のユーザーが既に存在する | 409 | UserAlreadyExistsException |
| データベースアクセス異常 | DB接続エラー、SQL実行エラー | 500 | DataAccessException |

### 例外処理フロー

#### MethodArgumentNotValidException

1. `@Valid` によるバリデーション失敗時にスロー
2. `GlobalExceptionHandler.handleValidationException()` でキャッチ
3. ProblemDetailを生成（status=400, title="Bad Request"）
4. バリデーションエラーの詳細を errors フィールドに設定
5. ResponseEntity<ProblemDetail>を返却

#### UserAlreadyExistsException

1. `UserApplicationService.register()` で重複検知時にスロー
2. トランザクションがロールバックされる
3. `GlobalExceptionHandler.handleUserAlreadyExistsException()` でキャッチ
4. ProblemDetailを生成（status=409, title="User Already Exists"）
5. ResponseEntity<ProblemDetail>を返却

#### DataAccessException

1. MyBatisがDB異常時にスロー
2. トランザクションがロールバックされる
3. `GlobalExceptionHandler.handleDataAccessException()` でキャッチ
4. エラーログを出力（ERROR レベル）
5. ProblemDetailを生成（status=500, title="Internal Server Error"）
6. ResponseEntity<ProblemDetail>を返却（詳細情報は含めない）

## データ変換

### String → UserName

```java
UserName userName = new UserName(command.getUserName());
```

UserNameのコンストラクタ内で以下の検証を実行：
- null チェック
- 3文字以上20文字以下のチェック
- 違反がある場合は IllegalArgumentException をスロー

### UserName → User（ファクトリ）

```java
UserId userId = new UserId(UUID.randomUUID().toString());
UserType userType = UserType.NORMAL;
User user = new User(userId, userName, userType);
```

### User → UserRecord

| User | UserRecord |
|------|------------|
| UserId | id (String) |
| UserName | name (String) |
| UserType | type (Integer) |

変換ロジック：
```java
UserRecord record = new UserRecord();
record.setId(user.getId().getValue());
record.setName(user.getName().getValue());
record.setType(user.getType().getCode());
```

### UserId → String

```java
String createdUserId = user.getId().getValue();
```

## トランザクション管理

### トランザクション境界

- `UserApplicationService.register()` メソッド全体
- `@Transactional` アノテーションにより自動管理

### トランザクション分離レベル

- デフォルト（READ COMMITTED）

### ロールバック条件

- RuntimeException（unchecked exception）がスローされた場合
- UserAlreadyExistsException、DataAccessException等

### コミット条件

- メソッドが正常終了した場合

## ビジネスルール

### ユーザー名の制約

- 3文字以上20文字以下であること
- 一意であること（重複不可）
- null不可

### ユーザーIDの生成

- UUID v4 を使用
- ファクトリで自動生成

### ユーザー種別のデフォルト値

- 新規登録時は NORMAL（code=0）

## パフォーマンス考慮事項

### 重複チェックの最適化

- name カラムにユニーク制約とインデックスを設定
- アプリケーション層での重複チェック後、DB制約でも保証

### トランザクションの最小化

- トランザクション内の処理を最小限に抑える
- 重複チェック → 登録 の順で実行

## ログ出力

### 出力レベルと内容

| レベル | タイミング | 内容 |
|--------|----------|------|
| INFO | メソッド開始時 | "Registering user: userName={}" |
| INFO | メソッド終了時 | "Registered user: userId={}, userName={}" |
| WARN | ユーザー重複時 | "User already exists: userName={}" |
| ERROR | 例外発生時 | "Failed to register user: userName={}", 例外スタックトレース |

## テスト観点

### 単体テスト

#### UserControllerTest
- 正常系：ユーザーが登録できること
- 異常系：バリデーションエラーの場合、400が返却されること
- 異常系：ユーザー重複の場合、409が返却されること

#### UserApplicationServiceTest
- 正常系：ファクトリでUserを生成し、リポジトリに保存できること
- 異常系：重複チェックでtrueが返された場合、UserAlreadyExistsExceptionがスローされること
- モック：IUserRepository、IUserFactory、UserServiceをモック化

#### UserServiceTest
- 正常系：同名ユーザーが存在しない場合、falseが返却されること
- 異常系：同名ユーザーが存在する場合、trueが返却されること
- モック：IUserRepositoryをモック化

#### MyBatisUserRepositoryTest
- 正常系：UserをUserRecordに変換し、保存できること
- モック：UserMapperをモック化

### 統合テスト

- Testcontainersを使用してPostgreSQLを起動
- 登録APIを呼び出し、データベースに保存されることを検証
- 同じユーザー名で2回登録し、2回目が409エラーになることを検証
- バリデーションエラーのケースを検証

## セキュリティ考慮事項

### 入力検証

- Bean Validationによる形式チェック
- UserNameの値オブジェクトによる追加検証

### SQLインジェクション対策

- MyBatisのプリペアドステートメントを使用
- パラメータバインディングにより安全性を確保

### 情報漏洩対策

- エラーメッセージは最小限にする
- 内部実装の詳細を漏らさない

## 備考

- ユーザー種別（type）は現状 NORMAL 固定だが、将来的にプレミアム会員登録機能を追加する可能性がある
- UUID v4 を使用することで、IDの推測を困難にする
- 重複チェックとDB制約の二重チェックにより、データ整合性を保証する
