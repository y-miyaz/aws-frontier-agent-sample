# 処理詳細仕様：ユーザー削除

## 基本情報

| 項目 | 内容 |
|------|------|
| API | DELETE /user/{id} |
| 機能名 | ユーザー削除 |
| 概要 | 指定されたIDのユーザーを削除する |
| トランザクション | 更新系（@Transactional） |

## 処理詳細

| 処理ステップID | 層 (Layer) | クラス名 / メソッド名 | 入力 | 出力 | 詳細な処理内容 |
|------------|------------|---------------------|------|------|--------------|
| STEP-001 | Controller | UserController.deleteUser(String id) | HTTP Request<br/>パスパラメータ: id | ResponseEntity<Void> | HTTPリクエストを受信し、パスパラメータのidを取得する。UserDeleteCommandを生成し、アプリケーションサービスの `delete()` を呼び出す。例外発生時は共通エラーハンドラに委譲する。 |
| STEP-002 | Controller | UserController（変換処理） | String id | UserDeleteCommand | パスパラメータのid（String）をUserDeleteCommandに設定する。 |
| STEP-003 | Application | UserApplicationService.delete(UserDeleteCommand) | UserDeleteCommand | void | トランザクションを開始する（@Transactional）。コマンドからuserIdを取得し、String → UserId変換を行う。リポジトリから指定IDのユーザーを取得する。ユーザーが存在しない場合は正常終了する（冪等性の担保）。ユーザーが存在する場合、リポジトリの `delete()` を呼び出して削除する。トランザクションをコミットする。 |
| STEP-004 | Application | UserApplicationService（変換処理） | String userId | UserId | String形式のuserIdをUserId値オブジェクトに変換する。`new UserId(userId)` を実行する。 |
| STEP-005 | Infrastructure | MyBatisUserRepository.findById(UserId) | UserId | Optional<User> | UserIdから文字列を取り出し、UserMapperの `selectById()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。結果が存在しない場合はOptional.empty()を返す。 |
| STEP-006 | Infrastructure | UserMapper.selectById(String id) | String id | UserRecord | users テーブルに対して `SELECT id, name, type FROM users WHERE id = ?` を実行し、結果行をUserRecordにマッピングする。結果が存在しない場合はnullを返す。 |
| STEP-007 | Application | UserApplicationService（存在チェック） | Optional<User> | - | Optionalが空の場合、正常終了する（冪等性の担保）。存在する場合は次のステップに進む。 |
| STEP-008 | Infrastructure | MyBatisUserRepository.delete(UserId) | UserId | void | UserIdから文字列を取り出し、UserMapperの `deleteById()` を呼び出す。削除を実行する。 |
| STEP-009 | Infrastructure | UserMapper.deleteById(String id) | String id | int | users テーブルに対して `DELETE FROM users WHERE id = ?` を実行する。影響行数を返却する。 |
| STEP-010 | Controller | UserController（レスポンス生成） | void | ResponseEntity<Void> | HTTPステータス200とボディなしのResponseEntityを生成して返却する。 |

## 入出力詳細

### 入力

#### パスパラメータ

| パラメータ名 | 型 | 必須 | 説明 | 例 |
|------------|-----|------|------|-----|
| id | String | ○ | ユーザーID（UUID形式） | 550e8400-e29b-41d4-a716-446655440000 |

### 出力

#### 正常系（200 OK）

レスポンスボディなし

#### エラー系（500 Internal Server Error - データベースアクセス異常）

```json
{
  "type": "about:blank",
  "title": "Internal Server Error",
  "status": 500,
  "detail": "An unexpected error occurred",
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

### 削除SQL

```sql
DELETE FROM users 
WHERE id = ?
```

### 使用テーブル

| テーブル名 | 操作 | 説明 |
|-----------|------|------|
| users | SELECT | ユーザー取得（id検索） |
| users | DELETE | ユーザー削除 |

### 使用カラム

| カラム名 | 型 | 説明 |
|---------|-----|------|
| id | VARCHAR | ユーザーID（UUID形式、主キー） |
| name | VARCHAR | ユーザー名 |
| type | INTEGER | ユーザー種別（0: NORMAL, 1: PREMIUM） |

### インデックス

| インデックス名 | カラム | 種類 |
|--------------|--------|------|
| PRIMARY KEY | id | 主キー |

## エラーハンドリング

### 想定されるエラー

| エラー種別 | 条件 | HTTPステータス | 例外クラス |
|-----------|------|---------------|-----------|
| データベースアクセス異常 | DB接続エラー、SQL実行エラー | 500 | DataAccessException |

### 例外処理フロー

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

### UserRecord → User

| UserRecord | User |
|------------|------|
| id (String) | UserId (値オブジェクト) |
| name (String) | UserName (値オブジェクト) |
| type (Integer) | UserType (列挙型) |

変換ロジック：
```java
User user = new User(
    new UserId(record.getId()),
    new UserName(record.getName()),
    UserType.fromCode(record.getType())
);
```

## トランザクション管理

### トランザクション境界

- `UserApplicationService.delete()` メソッド全体
- `@Transactional` アノテーションにより自動管理

### トランザクション分離レベル

- デフォルト（READ COMMITTED）

### ロールバック条件

- RuntimeException（unchecked exception）がスローされた場合
- DataAccessException等

### コミット条件

- メソッドが正常終了した場合

## ビジネスルール

### 冪等性の担保

- 存在しないユーザーの削除も成功として扱う
- 同じIDで複数回削除しても、常に200 OKを返す
- RESTful APIの DELETE メソッドの冪等性を保証

### 削除の実装方式

- 物理削除（レコードを完全に削除）
- 論理削除（削除フラグを立てる）は現状実装しない
- 将来的に論理削除が必要になった場合は、deleted_at カラムを追加

## パフォーマンス考慮事項

### インデックス活用

- 主キー（id）による検索・削除のため、インデックスが効率的に使用される
- 1件削除のため、パフォーマンス上の問題は発生しにくい

### トランザクションの最小化

- トランザクション内の処理を最小限に抑える
- ユーザー取得 → 削除 の順で実行

## ログ出力

### 出力レベルと内容

| レベル | タイミング | 内容 |
|--------|----------|------|
| INFO | メソッド開始時 | "Deleting user: userId={}" |
| INFO | メソッド終了時（削除実行） | "Deleted user: userId={}" |
| INFO | メソッド終了時（未存在） | "User not found, skipping delete: userId={}" |
| ERROR | 例外発生時 | "Failed to delete user: userId={}", 例外スタックトレース |

## テスト観点

### 単体テスト

#### UserControllerTest
- 正常系：ユーザーが削除できること
- 正常系：存在しないユーザーの削除も成功すること

#### UserApplicationServiceTest
- 正常系：リポジトリから取得したUserを削除できること
- 正常系：リポジトリがOptional.empty()を返した場合も正常終了すること
- モック：IUserRepositoryをモック化

#### MyBatisUserRepositoryTest
- 正常系：UserIdを文字列に変換し、削除できること
- モック：UserMapperをモック化

### 統合テスト

- Testcontainersを使用してPostgreSQLを起動
- ユーザーを登録後、削除APIを呼び出し、データベースから削除されることを検証
- 存在しないIDで削除し、200が返却されることを検証
- 同じIDで2回削除し、両方とも200が返却されることを検証（冪等性）

## セキュリティ考慮事項

### 認可

- 将来的に、ユーザーは自分自身の情報のみ削除可能とする制限を追加する可能性がある
- 管理者のみが他のユーザーを削除できるようにする
- Spring Securityの `@PreAuthorize` を使用した実装を検討

### 削除の取り消し

- 物理削除のため、削除後の復元は不可能
- 重要なデータの場合、論理削除の導入を検討
- 削除前に確認画面を表示する（フロントエンド側の実装）

### 情報漏洩対策

- エラーメッセージは最小限にする
- 内部実装の詳細を漏らさない
- ユーザーが存在するかどうかの情報も漏らさない（常に200を返す）

## 関連データの削除

### 現状

- ユーザーテーブルのみ削除
- 関連データは存在しない

### 将来的な考慮事項

- ユーザーに紐づくデータ（投稿、コメント等）が追加された場合の対応
- カスケード削除の設定
- 関連データの削除順序の制御
- トランザクション内で複数テーブルを削除

## パフォーマンス考慮事項（将来）

### 大量データの削除

- 関連データが大量にある場合、削除に時間がかかる可能性
- 非同期削除の検討
- バッチ削除の検討

## ログ出力（監査ログ）

### 将来的な実装

- 削除操作の監査ログを別テーブルに記録
- 誰が、いつ、どのユーザーを削除したかを記録
- 削除前のユーザー情報をスナップショットとして保存

## テスト観点（追加）

### 冪等性のテスト

- 同じIDで複数回削除を実行
- すべて200 OKが返却されることを確認
- データベースの状態が変わらないことを確認

### 並行削除のテスト

- 複数のスレッドから同時に同じユーザーを削除
- すべて正常終了することを確認
- データベースの整合性が保たれることを確認

## 備考

- 削除は冪等性を担保するため、存在しないユーザーの削除も成功として扱う
- RESTful APIの設計原則に従い、DELETE メソッドは冪等であるべき
- 将来的に論理削除が必要になった場合は、deleted_at カラムを追加し、削除フラグで管理する
- 物理削除から論理削除への移行は、既存のAPIの互換性を保ちながら実装可能
