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
| STEP-001 | Controller | UserController.updateUser(String id, UserUpdateRequest) | HTTP Request<br/>パスパラメータ: id<br/>リクエストボディ: UserUpdateRequest | ResponseEntity<Void> | HTTPリクエストを受信し、パスパラメータのidとリクエストボディをUserUpdateRequestにバインドする。`@Valid` によりバリデーションを実行する。正常な場合、UserUpdateCommandを生成し、アプリケーションサービスの `update()` を呼び出す。 |
| STEP-002 | Controller | UserController（変換処理） | String id, UserUpdateRequest | UserUpdateCommand | パスパラメータのidとUserUpdateRequestをUserUpdateCommandに変換する。userIdとuserNameを設定する。 |
| STEP-003 | Application | UserApplicationService.update(UserUpdateCommand) | UserUpdateCommand | void | トランザクションを開始する（@Transactional）。コマンドからuserIdを取得し、String → UserId変換を行う。リポジトリから指定IDのユーザーを取得する。ユーザーが存在しない場合はUserNotFoundExceptionをスローする。userNameが指定されている場合、String → UserName変換を行い、User.changeName()を呼び出す。ドメインサービスで重複チェックを行う。重複がない場合、リポジトリに保存する。トランザクションをコミットする。 |
| STEP-004 | Application | UserApplicationService（変換処理） | String userId | UserId | String形式のuserIdをUserId値オブジェクトに変換する。 |
| STEP-005 | Infrastructure | MyBatisUserRepository.findById(UserId) | UserId | Optional<User> | UserIdから文字列を取り出し、UserMapperの `selectById()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。 |
| STEP-006 | Application | UserApplicationService（存在チェック） | Optional<User> | User | Optionalが空の場合、UserNotFoundExceptionをスローする。存在する場合はUserを取り出す。 |
| STEP-007 | Application | UserApplicationService（変換処理） | String userName | UserName | userNameが指定されている場合、String形式のuserNameをUserName値オブジェクトに変換する。 |
| STEP-008 | Domain | User.changeName(UserName) | UserName | void | Userエンティティのnameフィールドを新しいUserNameで更新する。 |
| STEP-009 | Domain | UserService.exists(UserName) | UserName | boolean | リポジトリの `findByName()` を呼び出し、同名のユーザーが存在するか確認する。 |
| STEP-010 | Application | UserApplicationService（重複チェック） | boolean exists | - | existsがtrueの場合、取得したユーザーのIDが更新対象のユーザーIDと異なる場合のみ、UserAlreadyExistsExceptionをスローする。同じIDの場合は自分自身なので問題なし。 |
| STEP-011 | Infrastructure | MyBatisUserRepository.save(User) | User | void | UserエンティティをUserRecordに変換する。UserMapperの `merge()` を呼び出し、データベースに保存する。 |
| STEP-012 | Controller | UserController（レスポンス生成） | void | ResponseEntity<Void> | HTTPステータス200とボディなしのResponseEntityを生成して返却する。 |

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

## エラーハンドリング

### 想定されるエラー

| エラー種別 | 条件 | HTTPステータス | 例外クラス |
|-----------|------|---------------|-----------|
| ユーザー未存在 | 指定IDのユーザーが存在しない | 404 | UserNotFoundException |
| バリデーションエラー | userNameが3文字未満または20文字超過 | 400 | MethodArgumentNotValidException |
| ユーザー名重複 | 変更後のユーザー名が既に存在する | 409 | UserAlreadyExistsException |

## ビジネスルール

- ユーザー名は3文字以上20文字以下であること
- ユーザー名は一意であること
- 名前が指定されていない場合は更新しない

## 備考

- 重複チェックとDB制約の二重チェックにより、データ整合性を保証する
