# 処理詳細仕様：ユーザー更新

## 基本情報

| 項目 | 内容 |
|------|------|
| API | PUT /user/{id} |
| 機能名 | ユーザー更新 |
| 概要 | 指定されたIDのユーザー情報を更新する |
| トランザクション | 更新系（@Transactional） |

## 処理詳細

| 処理ステップID | 層 (Layer) | クラス名 / メソッド名 | 入力 | 出力 | 詳細な処理内容 |
|------------|------------|---------------------|------|------|--------------|
| STEP-001 | Controller | UserController.updateUser(String id, UserUpdateRequest) | HTTP Request<br/>パスパラメータ: id<br/>リクエストボディ: UserUpdateRequest | ResponseEntity<Void> | HTTPリクエストを受信し、パスパラメータのidとリクエストボディをUserUpdateRequestにバインドする。`@Valid` によりバリデーションを実行する。バリデーションエラーがある場合はMethodArgumentNotValidExceptionがスローされる。正常な場合、UserUpdateCommandを生成し、アプリケーションサービスの `update()` を呼び出す。 |
| STEP-002 | Controller | UserController（バリデーション） | UserUpdateRequest | - | Bean Validationによる入力検証を実行する。userName が指定されている場合、3文字以上20文字以下であることを検証する。違反がある場合はMethodArgumentNotValidExceptionをスローする。 |
| STEP-003 | Controller | UserController（変換処理） | String id, UserUpdateRequest | UserUpdateCommand | パスパラメータのidとUserUpdateRequestをUserUpdateCommandに変換する。userIdとuserNameを設定する。 |
| STEP-004 | Application | UserApplicationService.update(UserUpdateCommand) | UserUpdateCommand | void | トランザクションを開始する（@Transactional）。コマンドからuserIdを取得し、String → UserId変換を行う。リポジトリから指定IDのユーザーを取得する。ユーザーが存在しない場合はUserNotFoundExceptionをスローする。userNameが指定されている場合、String → UserName変換を行い、User.changeName()を呼び出す。ドメインサービスで重複チェックを行う。重複がある場合はUserAlreadyExistsExceptionをスローする。重複がない場合、リポジトリに保存する。トランザクションをコミットする。 |
| STEP-005 | Application | UserApplicationService（変換処理） | String userId | UserId | String形式のuserIdをUserId値オブジェクトに変換する。`new UserId(userId)` を実行する。 |
| STEP-006 | Infrastructure | MyBatisUserRepository.findById(UserId) | UserId | Optional<User> | UserIdから文字列を取り出し、UserMapperの `selectById()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。結果が存在しない場合はOptional.empty()を返す。 |
| STEP-007 | Infrastructure | UserMapper.selectById(String id) | String id | UserRecord | users テーブルに対して `SELECT id, name, type FROM users WHERE id = ?` を実行し、結果行をUserRecordにマッピングする。結果が存在しない場合はnullを返す。 |
| STEP-008 | Application | UserApplicationService（存在チェック） | Optional<User> | User | Optionalが空の場合、UserNotFoundExceptionをスローする。存在する場合はUserを取り出す。 |
| STEP-009 | Application | UserApplicationService（変換処理） | String userName | UserName | userNameが指定されている場合、String形式のuserNameをUserName値オブジェクトに変換する。`new UserName(userName)` を実行する。UserNameのコンストラクタ内で文字数検証が行われる。 |
| STEP-010 | Domain | User.changeName(UserName) | UserName | void | Userエンティティのnameフィールドを新しいUserNameで更新する。 |
| STEP-011 | Domain | UserService.exists(UserName) | UserName | boolean | リポジトリの `findByName()` を呼び出し、同名のユーザーが存在するか確認する。Optional<User>が空でない場合はtrue、空の場合はfalseを返す。 |
| STEP-012 | Infrastructure | MyBatisUserRepository.findByName(UserName) | UserName | Optional<User> | UserNameから文字列を取り出し、UserMapperの `selectByName()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。結果が存在しない場合はOptional.empty()を返す。 |
| STEP-013 | Infrastructure | UserMapper.selectByName(String name) | String name | UserRecord | users テーブルに対して `SELECT id, name, type FROM users WHERE name = ?` を実行し、結果行をUserRecordにマッピングする。結果が存在しない場合はnullを返す。 |
| STEP-014 | Application | UserApplicationService（重複チェック） | boolean exists | - | existsがtrueの場合、取得したユーザーのIDが更新対象のユーザーIDと異なる場合のみ、UserAlreadyExistsExceptionをスローする。同じIDの場合は自分自身なので問題なし。falseの場合は次のステップに進む。 |
| STEP-015 | Infrastructure | MyBatisUserRepository.save(User) | User | void | UserエンティティをUserRecordに変換する。UserMapperの `merge()` を呼び出し、データベースに保存する。MERGEステートメントにより、存在する場合はUPDATEを実行する。 |
| STEP-016 | Infrastructure | UserMapper.merge(UserRecord) | UserRecord | void | users テーブルに対して `MERGE INTO users (id, name, type) VALUES (?, ?, ?)` を実行する。影響行数が0の場合は例外をスローする。 |
| STEP-017 | Infrastructure | MyBatisUserRepository（変換処理） | User | UserRecord | UserエンティティをUserRecordに変換する。UserId、UserName、UserTypeから文字列・整数を取り出す。 |
| STEP-018 | Controller | UserController（レスポンス生成） | void | ResponseEntity<Void> | HTTPステータス200とボディなしのResponseEntityを生成して返却する。 |

## 入出力詳細

### 入力

#### パスパラメータ

| パラメータ名 | 型 | 必須 | 説明 | 例 |
|------------|-----|------|------|-----|
| id | String | ○ | ユーザーID（UUID形式） | 550e8400-e29b-41d4-a716-446655440000 |

#### リクエストボディ（UserUpdateRequest）

```json
{
  "userName": "newusername"
}
```

| フィールド名 | 型 | 必須 | バリデーション | 説明 |
|------------|-----|------|--------------|------|
| userName | String | - | @Size(min=3, max=20) | 変更後のユーザー名（3文字以上20文字以下）<br/>指定されていない場合は更新しない |

### 出力

#### 正常系（200 OK）

レスポンスボディなし

#### エラー系（400 Bad Request - バリデーションエラー）

```json
{
  "type": "about:blank",
  "title": "Bad Request",
  "status": 400,
  "detail": "Validation failed",
  "instance": "/user/550e8400-e29b-41d4-a716-446655440000",
  "errors": [
    {
      "field": "userName",
      "message": "size must be between 3 and 20"
    }
  ]
}
```

#### エラー系（404 Not Found - ユーザー未存在）

```json
{
  "type": "about:blank",
  "title": "User Not Found",
  "status": 404,
  "detail": "User with id '550e8400-e29b-41d4-a716-446655440000' not found",
  "instance": "/user/550e8400-e29b-41d4-a716-446655440000"
}
```

#### エラー系（409 Conflict - ユーザー名重複）

```json
{
  "type": "about:blank",
  "title": "User Already Exists",
  "status": 409,
  "detail": "User with name 'newusername' already exists",
  "instance": "/user/550e8400-e29b-41d4-a716-446655440000"
}
```

## データベースアクセス

### ユーザー取得SQL

```sql
SELECT id, name, type 
FROM users 
WHERE id = ?
```

### 重複チェックSQL

```sql
SELECT id, name, type 
FROM users 
WHERE name = ?
```

### 更新SQL（MERGE）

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
| users | SELECT | ユーザー取得（id検索） |
| users | SELECT | 重複チェック（name検索） |
| users | UPDATE | ユーザー更新 |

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
| ユーザー未存在 | 指定IDのユーザーが存在しない | 404 | UserNotFoundException |
| バリデーションエラー | userNameが3文字未満または20文字超過 | 400 | MethodArgumentNotValidException |
| ユーザー名重複 | 変更後のユーザー名が既に存在する | 409 | UserAlreadyExistsException |
| データベースアクセス異常 | DB接続エラー、SQL実行エラー | 500 | DataAccessException |

### 例外処理フロー

#### UserNotFoundException

1. `UserApplicationService.update()` でOptionalが空の場合にスロー
2. トランザクションがロールバックされる
3. `GlobalExceptionHandler.handleUserNotFoundException()` でキャッチ
4. ProblemDetailを生成（status=404, title="User Not Found"）
5. ResponseEntity<ProblemDetail>を返却

#### MethodArgumentNotValidException

1. `@Valid` によるバリデーション失敗時にスロー
2. `GlobalExceptionHandler.handleValidationException()` でキャッチ
3. ProblemDetailを生成（status=400, title="Bad Request"）
4. バリデーションエラーの詳細を errors フィールドに設定
5. ResponseEntity<ProblemDetail>を返却

#### UserAlreadyExistsException

1. `UserApplicationService.update()` で重複検知時にスロー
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

### String → UserId

```java
UserId userId = new UserId(command.getUserId());
```

### String → UserName

```java
UserName userName = new UserName(command.getUserName());
```

UserNameのコンストラクタ内で以下の検証を実行：
- null チェック
- 3文字以上20文字以下のチェック
- 違反がある場合は IllegalArgumentException をスロー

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

## トランザクション管理

### トランザクション境界

- `UserApplicationService.update()` メソッド全体
- `@Transactional` アノテーションにより自動管理

### トランザクション分離レベル

- デフォルト（READ COMMITTED）

### ロールバック条件

- RuntimeException（unchecked exception）がスローされた場合
- UserNotFoundException、UserAlreadyExistsException、DataAccessException等

### コミット条件

- メソッドが正常終了した場合

## ビジネスルール

### ユーザー名の制約

- 3文字以上20文字以下であること
- 一意であること（重複不可）
- 指定されていない場合は更新しない

### 重複チェックのロジック

- 変更後のユーザー名で検索
- 検索結果が存在し、かつそのユーザーIDが更新対象のユーザーIDと異なる場合のみエラー
- 自分自身の名前を変更しない場合（同じ名前で更新）は許可

### 更新対象

- 現状はユーザー名のみ更新可能
- ユーザー種別（type）は更新不可

## パフォーマンス考慮事項

### インデックス活用

- 主キー（id）による検索のため、インデックスが効率的に使用される
- name カラムにユニーク制約とインデックスを設定

### トランザクションの最小化

- トランザクション内の処理を最小限に抑える
- ユーザー取得 → 名前変更 → 重複チェック → 更新 の順で実行

### 楽観的ロック

- 将来的に、バージョン番号による楽観的ロックの導入を検討
- 同時更新時の競合を検知

## ログ出力

### 出力レベルと内容

| レベル | タイミング | 内容 |
|--------|----------|------|
| INFO | メソッド開始時 | "Updating user: userId={}, userName={}" |
| INFO | メソッド終了時 | "Updated user: userId={}, userName={}" |
| WARN | ユーザー未存在時 | "User not found: userId={}" |
| WARN | ユーザー名重複時 | "User name already exists: userName={}" |
| ERROR | 例外発生時 | "Failed to update user: userId={}", 例外スタックトレース |

## テスト観点

### 単体テスト

#### UserControllerTest
- 正常系：ユーザーが更新できること
- 異常系：ユーザーが存在しない場合、404が返却されること
- 異常系：バリデーションエラーの場合、400が返却されること
- 異常系：ユーザー名重複の場合、409が返却されること

#### UserApplicationServiceTest
- 正常系：リポジトリから取得したUserの名前を変更し、保存できること
- 異常系：リポジトリがOptional.empty()を返した場合、UserNotFoundExceptionがスローされること
- 異常系：重複チェックでtrueが返された場合、UserAlreadyExistsExceptionがスローされること
- 正常系：同じ名前で更新する場合、重複エラーにならないこと
- モック：IUserRepository、UserServiceをモック化

#### UserServiceTest
- 正常系：同名ユーザーが存在しない場合、falseが返却されること
- 異常系：同名ユーザーが存在する場合、trueが返却されること
- モック：IUserRepositoryをモック化

#### UserTest
- 正常系：changeName()で名前が変更されること
- 異常系：不正な名前でchangeName()を呼び出した場合、例外がスローされること

#### MyBatisUserRepositoryTest
- 正常系：UserをUserRecordに変換し、更新できること
- モック：UserMapperをモック化

### 統合テスト

- Testcontainersを使用してPostgreSQLを起動
- ユーザーを登録後、更新APIを呼び出し、データベースが更新されることを検証
- 存在しないIDで更新し、404が返却されることを検証
- 別のユーザーと同じ名前に更新し、409が返却されることを検証
- 同じ名前で更新し、正常終了することを検証

## セキュリティ考慮事項

### 認可

- 将来的に、ユーザーは自分自身の情報のみ更新可能とする制限を追加する可能性がある
- Spring Securityの `@PreAuthorize` を使用した実装を検討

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

- ユーザー名が指定されていない場合は更新しない（部分更新）
- 将来的に、他のフィールド（メールアドレス、プロフィール等）の更新機能を追加する可能性がある
- 重複チェックとDB制約の二重チェックにより、データ整合性を保証する
