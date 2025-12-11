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

## エラーハンドリング

### 想定されるエラー

| エラー種別 | 条件 | HTTPステータス | 例外クラス |
|-----------|------|---------------|-----------|
| バリデーションエラー | userNameが3文字未満または20文字超過 | 400 | MethodArgumentNotValidException |
| 重複エラー | 同名のユーザーが既に存在する | 409 | UserAlreadyExistsException |
| データベースアクセス異常 | DB接続エラー、SQL実行エラー | 500 | DataAccessException |

## ビジネスルール

- ユーザー名は3文字以上20文字以下であること
- ユーザー名は一意であること
- ユーザー種別のデフォルト値は NORMAL（code=0）

## 備考

- UUID v4 を使用することで、IDの推測を困難にする
- 重複チェックとDB制約の二重チェックにより、データ整合性を保証する
