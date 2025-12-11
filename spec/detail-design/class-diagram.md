# クラス図

## 概要

ユーザー管理APIの詳細設計におけるクラス構成を示す。
レイヤードアーキテクチャに基づき、Presentation層、Application層、Domain層、Infrastructure層の各層で必要なクラス/インターフェースを定義する。

## クラス図（Mermaid）

```mermaid
classDiagram
    %% Presentation層
    class UserController {
        -UserApplicationService userApplicationService
        +getUserList() ResponseEntity~UserListResponse~
        +getUser(String id) ResponseEntity~UserDetailResponse~
        +createUser(UserCreateRequest request) ResponseEntity~UserCreateResponse~
        +updateUser(String id, UserUpdateRequest request) ResponseEntity~Void~
        +deleteUser(String id) ResponseEntity~Void~
    }

    class UserListResponse {
        -List~UserSummary~ users
        +getUsers() List~UserSummary~
    }

    class UserSummary {
        -String id
        -String name
        +getId() String
        +getName() String
    }

    class UserDetailResponse {
        -UserSummary user
        +getUser() UserSummary
    }

    class UserCreateRequest {
        -String userName
        +getUserName() String
    }

    class UserCreateResponse {
        -String createdUserId
        +getCreatedUserId() String
    }

    class UserUpdateRequest {
        -String userName
        +getUserName() String
    }

    class GlobalExceptionHandler {
        +handleUserNotFoundException(UserNotFoundException ex) ResponseEntity~ProblemDetail~
        +handleUserAlreadyExistsException(UserAlreadyExistsException ex) ResponseEntity~ProblemDetail~
        +handleValidationException(MethodArgumentNotValidException ex) ResponseEntity~ProblemDetail~
    }

    %% Application層
    class UserApplicationService {
        -IUserRepository userRepository
        -IUserFactory userFactory
        -UserService userService
        +getUserList() UserListResult
        +getUser(UserGetCommand command) UserGetResult
        +register(UserRegisterCommand command) UserRegisterResult
        +update(UserUpdateCommand command) void
        +delete(UserDeleteCommand command) void
    }

    class UserGetCommand {
        -String userId
        +getUserId() String
    }

    class UserRegisterCommand {
        -String userName
        +getUserName() String
    }

    class UserUpdateCommand {
        -String userId
        -String userName
        +getUserId() String
        +getUserName() String
    }

    class UserDeleteCommand {
        -String userId
        +getUserId() String
    }

    class UserListResult {
        -List~UserData~ users
        +getUsers() List~UserData~
    }

    class UserGetResult {
        -UserData user
        +getUser() UserData
    }

    class UserRegisterResult {
        -String createdUserId
        +getCreatedUserId() String
    }

    class UserData {
        -String id
        -String name
        +getId() String
        +getName() String
    }

    %% Domain層
    class User {
        -UserId id
        -UserName name
        -UserType type
        +User(UserId id, UserName name, UserType type)
        +getId() UserId
        +getName() UserName
        +getType() UserType
        +changeName(UserName newName) void
    }

    class UserId {
        -String value
        +UserId(String value)
        +getValue() String
        +equals(Object o) boolean
        +hashCode() int
    }

    class UserName {
        -String value
        +UserName(String value)
        +getValue() String
        +equals(Object o) boolean
        +hashCode() int
    }

    class UserType {
        <<enumeration>>
        NORMAL
        PREMIUM
        -int code
        +getCode() int
        +fromCode(int code) UserType
    }

    class UserService {
        -IUserRepository userRepository
        +exists(UserName userName) boolean
    }

    class IUserRepository {
        <<interface>>
        +findAll() List~User~
        +findById(UserId id) Optional~User~
        +findByName(UserName name) Optional~User~
        +save(User user) void
        +delete(UserId id) void
    }

    class IUserFactory {
        <<interface>>
        +create(UserName name) User
    }

    class UserNotFoundException {
        -String userId
        +UserNotFoundException(String userId)
        +getUserId() String
    }

    class UserAlreadyExistsException {
        -String userName
        +UserAlreadyExistsException(String userName)
        +getUserName() String
    }

    %% Infrastructure層
    class MyBatisUserRepository {
        -UserMapper userMapper
        +findAll() List~User~
        +findById(UserId id) Optional~User~
        +findByName(UserName name) Optional~User~
        +save(User user) void
        +delete(UserId id) void
    }

    class UserMapper {
        <<interface>>
        +selectAll() List~UserRecord~
        +selectById(String id) UserRecord
        +selectByName(String name) UserRecord
        +merge(UserRecord record) void
        +deleteById(String id) int
    }

    class UserRecord {
        -String id
        -String name
        -Integer type
        +getId() String
        +getName() String
        +getType() Integer
        +setId(String id) void
        +setName(String name) void
        +setType(Integer type) void
    }

    class UserFactoryImpl {
        +create(UserName name) User
    }

    class UserIdTypeHandler {
        +setParameter(PreparedStatement ps, int i, UserId parameter, JdbcType jdbcType) void
        +getResult(ResultSet rs, String columnName) UserId
        +getResult(ResultSet rs, int columnIndex) UserId
        +getResult(CallableStatement cs, int columnIndex) UserId
    }

    class UserNameTypeHandler {
        +setParameter(PreparedStatement ps, int i, UserName parameter, JdbcType jdbcType) void
        +getResult(ResultSet rs, String columnName) UserName
        +getResult(ResultSet rs, int columnIndex) UserName
        +getResult(CallableStatement cs, int columnIndex) UserName
    }

    %% 依存関係
    UserController --> UserApplicationService
    UserController ..> UserListResponse
    UserController ..> UserDetailResponse
    UserController ..> UserCreateRequest
    UserController ..> UserCreateResponse
    UserController ..> UserUpdateRequest
    UserListResponse --> UserSummary
    UserDetailResponse --> UserSummary

    UserApplicationService --> IUserRepository
    UserApplicationService --> IUserFactory
    UserApplicationService --> UserService
    UserApplicationService ..> UserGetCommand
    UserApplicationService ..> UserRegisterCommand
    UserApplicationService ..> UserUpdateCommand
    UserApplicationService ..> UserDeleteCommand
    UserApplicationService ..> UserListResult
    UserApplicationService ..> UserGetResult
    UserApplicationService ..> UserRegisterResult
    UserListResult --> UserData
    UserGetResult --> UserData

    UserService --> IUserRepository

    User --> UserId
    User --> UserName
    User --> UserType

    MyBatisUserRepository ..|> IUserRepository
    MyBatisUserRepository --> UserMapper
    MyBatisUserRepository ..> UserRecord

    UserFactoryImpl ..|> IUserFactory

    UserMapper ..> UserRecord

    UserIdTypeHandler ..> UserId
    UserNameTypeHandler ..> UserName

    GlobalExceptionHandler ..> UserNotFoundException
    GlobalExceptionHandler ..> UserAlreadyExistsException
```

## クラス詳細

### Presentation層

#### UserController
- **責務**: HTTPリクエストを受け取り、アプリケーションサービスを呼び出し、HTTPレスポンスを返却する
- **主要な属性**:
  - `userApplicationService`: アプリケーションサービス
- **主要なメソッド**:
  - `getUserList()`: ユーザー一覧取得
  - `getUser(String id)`: ユーザー詳細取得
  - `createUser(UserCreateRequest)`: ユーザー登録
  - `updateUser(String, UserUpdateRequest)`: ユーザー更新
  - `deleteUser(String)`: ユーザー削除

#### DTO（Request/Response）
- **UserListResponse**: ユーザー一覧レスポンス
- **UserSummary**: ユーザー概要情報
- **UserDetailResponse**: ユーザー詳細レスポンス
- **UserCreateRequest**: ユーザー登録リクエスト
- **UserCreateResponse**: ユーザー登録レスポンス
- **UserUpdateRequest**: ユーザー更新リクエスト

#### GlobalExceptionHandler
- **責務**: 例外をキャッチしてProblemDetailに変換する
- **主要なメソッド**:
  - `handleUserNotFoundException()`: ユーザー未存在例外のハンドリング（404）
  - `handleUserAlreadyExistsException()`: ユーザー重複例外のハンドリング（409）
  - `handleValidationException()`: バリデーション例外のハンドリング（400）

### Application層

#### UserApplicationService
- **責務**: ユースケースの進行管理、トランザクション境界の制御
- **主要な属性**:
  - `userRepository`: ユーザーリポジトリ
  - `userFactory`: ユーザーファクトリ
  - `userService`: ユーザードメインサービス
- **主要なメソッド**:
  - `getUserList()`: ユーザー一覧取得
  - `getUser(UserGetCommand)`: ユーザー詳細取得
  - `register(UserRegisterCommand)`: ユーザー登録
  - `update(UserUpdateCommand)`: ユーザー更新
  - `delete(UserDeleteCommand)`: ユーザー削除

#### Command/Result
- **UserGetCommand**: ユーザー取得コマンド
- **UserRegisterCommand**: ユーザー登録コマンド
- **UserUpdateCommand**: ユーザー更新コマンド
- **UserDeleteCommand**: ユーザー削除コマンド
- **UserListResult**: ユーザー一覧結果
- **UserGetResult**: ユーザー取得結果
- **UserRegisterResult**: ユーザー登録結果
- **UserData**: ユーザーデータ（DTO）

### Domain層

#### User（集約ルート）
- **責務**: ユーザーのビジネスルールをカプセル化
- **主要な属性**:
  - `id`: ユーザーID（値オブジェクト）
  - `name`: ユーザー名（値オブジェクト）
  - `type`: ユーザー種別（列挙型）
- **主要なメソッド**:
  - `User(UserId, UserName, UserType)`: コンストラクタ
  - `changeName(UserName)`: ユーザー名変更

#### UserId（値オブジェクト）
- **責務**: ユーザーIDの表現と検証
- **主要な属性**:
  - `value`: ID文字列
- **主要なメソッド**:
  - `UserId(String)`: コンストラクタ
  - `getValue()`: 値の取得
  - `equals()`, `hashCode()`: 等価性判定

#### UserName（値オブジェクト）
- **責務**: ユーザー名の表現と検証（3文字以上20文字以下）
- **主要な属性**:
  - `value`: 名前文字列
- **主要なメソッド**:
  - `UserName(String)`: コンストラクタ（バリデーション含む）
  - `getValue()`: 値の取得
  - `equals()`, `hashCode()`: 等価性判定

#### UserType（列挙型）
- **責務**: ユーザー種別の表現
- **列挙値**:
  - `NORMAL`: 通常ユーザー（code=0）
  - `PREMIUM`: プレミアムユーザー（code=1）
- **主要なメソッド**:
  - `getCode()`: コード値取得
  - `fromCode(int)`: コードから列挙値への変換

#### UserService（ドメインサービス）
- **責務**: 複数のユーザーエンティティにまたがるビジネスルール
- **主要な属性**:
  - `userRepository`: ユーザーリポジトリ
- **主要なメソッド**:
  - `exists(UserName)`: 同名ユーザーの存在確認

#### IUserRepository（インターフェース）
- **責務**: ユーザーの永続化操作の抽象化
- **主要なメソッド**:
  - `findAll()`: 全ユーザー取得
  - `findById(UserId)`: ID指定取得
  - `findByName(UserName)`: 名前指定取得
  - `save(User)`: ユーザー保存
  - `delete(UserId)`: ユーザー削除

#### IUserFactory（インターフェース）
- **責務**: ユーザーエンティティの生成
- **主要なメソッド**:
  - `create(UserName)`: ユーザー生成（IDは自動採番）

#### 例外クラス
- **UserNotFoundException**: ユーザー未存在例外
- **UserAlreadyExistsException**: ユーザー重複例外

### Infrastructure層

#### MyBatisUserRepository
- **責務**: IUserRepositoryの実装、MyBatisマッパーとドメインモデルの変換
- **主要な属性**:
  - `userMapper`: MyBatisマッパー
- **主要なメソッド**:
  - IUserRepositoryのすべてのメソッドを実装

#### UserMapper（MyBatis Interface）
- **責務**: SQLマッピング定義
- **主要なメソッド**:
  - `selectAll()`: 全件取得
  - `selectById(String)`: ID指定取得
  - `selectByName(String)`: 名前指定取得
  - `merge(UserRecord)`: MERGE（INSERT or UPDATE）
  - `deleteById(String)`: 削除

#### UserRecord
- **責務**: データベースレコードの表現
- **主要な属性**:
  - `id`: ユーザーID
  - `name`: ユーザー名
  - `type`: ユーザー種別コード

#### UserFactoryImpl
- **責務**: IUserFactoryの実装、ユーザーエンティティの生成
- **主要なメソッド**:
  - `create(UserName)`: UUIDでIDを生成し、Userエンティティを生成

#### TypeHandler
- **UserIdTypeHandler**: UserId ↔ String の変換
- **UserNameTypeHandler**: UserName ↔ String の変換

## パッケージ構成

```
com.example/
├── controller/                    # Presentation層
│   ├── UserController
│   └── GlobalExceptionHandler
├── dto/                           # DTO
│   ├── UserListResponse
│   ├── UserSummary
│   ├── UserDetailResponse
│   ├── UserCreateRequest
│   ├── UserCreateResponse
│   └── UserUpdateRequest
├── service/                       # Application層
│   ├── UserApplicationService
│   ├── UserGetCommand
│   ├── UserRegisterCommand
│   ├── UserUpdateCommand
│   ├── UserDeleteCommand
│   ├── UserListResult
│   ├── UserGetResult
│   ├── UserRegisterResult
│   └── UserData
├── domain/                        # Domain層
│   ├── model/
│   │   ├── User
│   │   ├── UserId
│   │   ├── UserName
│   │   ├── UserType
│   │   ├── UserNotFoundException
│   │   └── UserAlreadyExistsException
│   ├── repository/
│   │   ├── IUserRepository
│   │   └── IUserFactory
│   └── service/
│       └── UserService
└── infrastructure/                # Infrastructure層
    └── mybatis/
        ├── repository/
        │   └── MyBatisUserRepository
        ├── mapper/
        │   ├── UserMapper (interface)
        │   └── UserMapper.xml
        ├── record/
        │   └── UserRecord
        ├── factory/
        │   └── UserFactoryImpl
        └── typehandler/
            ├── UserIdTypeHandler
            └── UserNameTypeHandler
```
