# 処理詳細仕様：ユーザー詳細取得

## 基本情報

| 項目 | 内容 |
|------|------|
| API | GET /user/{id} |
| 機能名 | ユーザー詳細取得 |
| 概要 | 指定されたIDのユーザー詳細情報を取得する |
| トランザクション | 読み取り専用（@Transactional(readOnly = true)） |

## 処理詳細

| 処理ステップID | 層 (Layer) | クラス名 / メソッド名 | 入力 | 出力 | 詳細な処理内容 |
|------------|------------|---------------------|------|------|--------------|
| STEP-001 | Controller | UserController.getUser(String id) | HTTP Request<br/>パスパラメータ: id | ResponseEntity<UserDetailResponse> | HTTPリクエストを受信し、パスパラメータのidを取得する。UserGetCommandを生成し、アプリケーションサービスの `getUser()` を呼び出す。例外発生時は共通エラーハンドラに委譲する。 |
| STEP-002 | Controller | UserController（変換処理） | String id | UserGetCommand | パスパラメータのid（String）をUserGetCommandに設定する。 |
| STEP-003 | Application | UserApplicationService.getUser(UserGetCommand) | UserGetCommand | UserGetResult | コマンドからuserIdを取得し、String → UserId変換を行う。リポジトリから指定IDのユーザーを取得する。ユーザーが存在しない場合はUserNotFoundExceptionをスローする。存在する場合はUserをUserDataに変換してUserGetResultを返却する。 |
| STEP-004 | Application | UserApplicationService（変換処理） | String userId | UserId | String形式のuserIdをUserId値オブジェクトに変換する。`new UserId(userId)` を実行する。 |
| STEP-005 | Infrastructure | MyBatisUserRepository.findById(UserId) | UserId | Optional<User> | UserIdから文字列を取り出し、UserMapperの `selectById()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。結果が存在しない場合はOptional.empty()を返す。 |
| STEP-006 | Infrastructure | UserMapper.selectById(String id) | String id | UserRecord | users テーブルに対して `SELECT id, name, type FROM users WHERE id = ?` を実行し、結果行をUserRecordにマッピングする。結果が存在しない場合はnullを返す。 |
| STEP-007 | Infrastructure | MyBatisUserRepository（変換処理） | UserRecord | User | UserRecordをUserエンティティに変換する。UserId、UserName、UserTypeの値オブジェクトを生成する。 |
| STEP-008 | Application | UserApplicationService（存在チェック） | Optional<User> | User | Optionalが空の場合、UserNotFoundExceptionをスローする。存在する場合はUserを取り出す。 |
| STEP-009 | Application | UserApplicationService（変換処理） | User | UserData | UserエンティティをUserDataに変換する。UserId、UserNameから文字列を取り出す。 |
| STEP-010 | Application | UserApplicationService（結果生成） | UserData | UserGetResult | UserDataをUserGetResultに設定して返却する。 |
| STEP-011 | Controller | UserController（変換処理） | UserGetResult | UserDetailResponse | UserGetResultをUserDetailResponseに変換する。UserDataをUserSummaryに変換する。 |
| STEP-012 | Controller | UserController（レスポンス生成） | UserDetailResponse | ResponseEntity<UserDetailResponse> | HTTPステータス200とUserDetailResponseを含むResponseEntityを生成して返却する。 |

## 入出力詳細

### 入力

#### パスパラメータ

| パラメータ名 | 型 | 必須 | 説明 | 例 |
|------------|-----|------|------|-----|
| id | String | ○ | ユーザーID（UUID形式） | 550e8400-e29b-41d4-a716-446655440000 |

### 出力

#### 正常系（200 OK）

```json
{
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "testuser"
  }
}
```

#### エラー系（404 Not Found）

```json
{
  "type": "about:blank",
  "title": "User Not Found",
  "status": 404,
  "detail": "User with id '550e8400-e29b-41d4-a716-446655440000' not found",
  "instance": "/user/550e8400-e29b-41d4-a716-446655440000"
}
```

## データベースアクセス

### SQL

```sql
SELECT id, name, type 
FROM users 
WHERE id = ?
```

### 使用テーブル

| テーブル名 | 操作 | 説明 |
|-----------|------|------|
| users | SELECT | 指定IDのユーザー情報を取得 |

## エラーハンドリング

### 想定されるエラー

| エラー種別 | 条件 | HTTPステータス | 例外クラス |
|-----------|------|---------------|-----------|
| ユーザー未存在 | 指定IDのユーザーが存在しない | 404 | UserNotFoundException |
| データベースアクセス異常 | DB接続エラー、SQL実行エラー | 500 | DataAccessException |

## 備考

- この機能は参照系のため、トランザクション分離レベルは READ COMMITTED で十分
- `@Transactional(readOnly = true)` を付与することで、データベースへの最適化ヒントを提供
