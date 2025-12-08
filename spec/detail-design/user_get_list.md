# 処理詳細仕様：ユーザー一覧取得

## 基本情報

| 項目 | 内容 |
|------|------|
| API | GET /user |
| 機能名 | ユーザー一覧取得 |
| 概要 | 登録されている全ユーザーの一覧を取得する |
| トランザクション | 読み取り専用（@Transactional(readOnly = true)） |

## 処理詳細

| 処理ステップID | 層 (Layer) | クラス名 / メソッド名 | 入力 | 出力 | 詳細な処理内容 |
|------------|------------|---------------------|------|------|--------------|
| STEP-001 | Controller | UserController.getUserList() | HTTP Request | ResponseEntity<UserListResponse> | HTTPリクエストを受信し、アプリケーションサービスの `getUserList()` を呼び出す。例外発生時は共通エラーハンドラに委譲する。 |
| STEP-002 | Application | UserApplicationService.getUserList() | なし | UserListResult | リポジトリから全ユーザーを取得し、ドメインモデル（User）からDTO（UserData）へ変換する。0件の場合は空リストを返す。 |
| STEP-003 | Infrastructure | MyBatisUserRepository.findAll() | なし | List<User> | UserMapperの `selectAll()` を呼び出し、取得したUserRecordをUserエンティティにマッピングする。 |
| STEP-004 | Infrastructure | UserMapper.selectAll() | なし | List<UserRecord> | users テーブルに対して `SELECT id, name, type FROM users` を実行し、結果行をUserRecordにマッピングする。 |
| STEP-005 | Infrastructure | MyBatisUserRepository（変換処理） | List<UserRecord> | List<User> | UserRecordをUserエンティティに変換する。UserId、UserName、UserTypeの値オブジェクトを生成する。 |
| STEP-006 | Application | UserApplicationService（変換処理） | List<User> | UserListResult | UserエンティティをUserDataに変換する。UserId、UserNameから文字列を取り出す。 |
| STEP-007 | Controller | UserController（変換処理） | UserListResult | UserListResponse | UserListResultをUserListResponseに変換する。UserDataをUserSummaryに変換する。 |
| STEP-008 | Controller | UserController（レスポンス生成） | UserListResponse | ResponseEntity<UserListResponse> | HTTPステータス200とUserListResponseを含むResponseEntityを生成して返却する。 |

## 入出力詳細

### 入力

なし

### 出力

#### UserListResponse

```json
{
  "users": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "testuser1"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "name": "testuser2"
    }
  ]
}
```

#### 0件の場合

```json
{
  "users": []
}
```

## データベースアクセス

### SQL

```sql
SELECT id, name, type FROM users
```

### 使用テーブル

| テーブル名 | 操作 | 説明 |
|-----------|------|------|
| users | SELECT | 全ユーザー情報を取得 |

### 使用カラム

| カラム名 | 型 | 説明 |
|---------|-----|------|
| id | VARCHAR | ユーザーID（UUID形式） |
| name | VARCHAR | ユーザー名 |
| type | INTEGER | ユーザー種別（0: NORMAL, 1: PREMIUM） |

## エラーハンドリング

### 想定されるエラー

なし（データが0件の場合も正常終了）

### 例外処理

- データベースアクセス異常時は、MyBatisが `DataAccessException` をスローする
- 共通エラーハンドラで500エラーとして処理される
- エラーログを出力し、ProblemDetailを返却する

## データ変換

### UserRecord → User

| UserRecord | User |
|------------|------|
| id (String) | UserId (値オブジェクト) |
| name (String) | UserName (値オブジェクト) |
| type (Integer) | UserType (列挙型) |

変換ロジック：
- `UserId`: `new UserId(record.getId())`
- `UserName`: `new UserName(record.getName())`
- `UserType`: `UserType.fromCode(record.getType())`

### User → UserData

| User | UserData |
|------|----------|
| UserId | id (String) |
| UserName | name (String) |

変換ロジック：
- `id`: `user.getId().getValue()`
- `name`: `user.getName().getValue()`

### UserData → UserSummary

| UserData | UserSummary |
|----------|-------------|
| id (String) | id (String) |
| name (String) | name (String) |

変換ロジック：
- そのままマッピング（同一構造）

## パフォーマンス考慮事項

### 現状の実装

- 全件取得のため、ユーザー数が増加すると性能劣化の可能性がある
- インデックス：主キー（id）のみ

### 将来的な改善案

- ページング機能の追加（LIMIT/OFFSET または キーセットページング）
- 必要に応じてキャッシュの導入
- ユーザー数が1万件を超える場合はページング必須

## ログ出力

### 出力レベルと内容

| レベル | タイミング | 内容 |
|--------|----------|------|
| INFO | メソッド開始時 | "Fetching user list" |
| INFO | メソッド終了時 | "Fetched user list: count={}" |
| ERROR | 例外発生時 | "Failed to fetch user list", 例外スタックトレース |

## テスト観点

### 単体テスト

#### UserControllerTest
- 正常系：ユーザー一覧が取得できること
- 0件の場合：空配列が返却されること

#### UserApplicationServiceTest
- 正常系：リポジトリから取得したUserをUserDataに変換できること
- 0件の場合：空のUserListResultが返却されること

#### MyBatisUserRepositoryTest
- 正常系：UserRecordをUserに変換できること
- 0件の場合：空のListが返却されること

### 統合テスト

- Testcontainersを使用してPostgreSQLを起動
- 実際のデータを登録し、一覧取得APIを呼び出して結果を検証
- 0件の場合も検証

## 備考

- この機能は参照系のため、トランザクション分離レベルは READ COMMITTED で十分
- `@Transactional(readOnly = true)` を付与することで、データベースへの最適化ヒントを提供
- ユーザー種別（type）は現状使用していないが、将来的な拡張のために取得する
