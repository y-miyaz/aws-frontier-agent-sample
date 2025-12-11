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
| STEP-004 | Application | UserApplicationService（変換処理） | String userId | UserId | String形式のuserIdをUserId値オブジェクトに変換する。 |
| STEP-005 | Infrastructure | MyBatisUserRepository.findById(UserId) | UserId | Optional<User> | UserIdから文字列を取り出し、UserMapperの `selectById()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。結果が存在しない場合はOptional.empty()を返す。 |
| STEP-006 | Application | UserApplicationService（存在チェック） | Optional<User> | - | Optionalが空の場合、正常終了する（冪等性の担保）。存在する場合は次のステップに進む。 |
| STEP-007 | Infrastructure | MyBatisUserRepository.delete(UserId) | UserId | void | UserIdから文字列を取り出し、UserMapperの `deleteById()` を呼び出す。削除を実行する。 |
| STEP-008 | Infrastructure | UserMapper.deleteById(String id) | String id | int | users テーブルに対して `DELETE FROM users WHERE id = ?` を実行する。影響行数を返却する。 |
| STEP-009 | Controller | UserController（レスポンス生成） | void | ResponseEntity<Void> | HTTPステータス200とボディなしのResponseEntityを生成して返却する。 |

## 入出力詳細

### 入力

#### パスパラメータ

| パラメータ名 | 型 | 必須 | 説明 | 例 |
|------------|-----|------|------|-----|
| id | String | ○ | ユーザーID（UUID形式） | 550e8400-e29b-41d4-a716-446655440000 |

### 出力

#### 正常系（200 OK）

レスポンスボディなし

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

## エラーハンドリング

### 想定されるエラー

| エラー種別 | 条件 | HTTPステータス | 例外クラス |
|-----------|------|---------------|-----------|
| データベースアクセス異常 | DB接続エラー、SQL実行エラー | 500 | DataAccessException |

## ビジネスルール

### 冪等性の担保

- 存在しないユーザーの削除も成功として扱う
- 同じIDで複数回削除しても、常に200 OKを返す
- RESTful APIの DELETE メソッドの冪等性を保証

### 削除の実装方式

- 物理削除（レコードを完全に削除）
- 論理削除（削除フラグを立てる）は現状実装しない
- 将来的に論理削除が必要になった場合は、deleted_at カラムを追加

## 備考

- 削除は冪等性を担保するため、存在しないユーザーの削除も成功として扱う
- RESTful APIの設計原則に従い、DELETE メソッドは冪等であるべき
- 物理削除から論理削除への移行は、既存のAPIの互換性を保ちながら実装可能
