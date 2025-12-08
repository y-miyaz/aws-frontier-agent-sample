# シーケンス図

## 概要

ユーザー管理APIの各機能における処理フローをシーケンス図で表現する。
クライアントからのHTTPリクエストがController、Application Service、Domain、Repository、DBを経由してレスポンスが返却されるまでの流れを示す。

## 1. ユーザー一覧取得（GET /user）

### 正常系

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Repo as IUserRepository<br/>(MyBatisUserRepository)
    participant Mapper as UserMapper
    participant DB as users table

    C->>Ctrl: GET /user
    activate Ctrl
    
    Ctrl->>App: getUserList()
    activate App
    
    App->>Repo: findAll()
    activate Repo
    
    Repo->>Mapper: selectAll()
    activate Mapper
    
    Mapper->>DB: SELECT id, name, type FROM users
    activate DB
    DB-->>Mapper: List<UserRecord>
    deactivate DB
    
    Mapper-->>Repo: List<UserRecord>
    deactivate Mapper
    
    Note over Repo: UserRecord → User変換
    Repo-->>App: List<User>
    deactivate Repo
    
    Note over App: User → UserData変換
    App-->>Ctrl: UserListResult
    deactivate App
    
    Note over Ctrl: UserListResult → UserListResponse変換
    Ctrl-->>C: 200 OK + UserListResponse
    deactivate Ctrl
```

### 0件の場合

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Repo as IUserRepository
    participant DB as users table

    C->>Ctrl: GET /user
    Ctrl->>App: getUserList()
    App->>Repo: findAll()
    Repo->>DB: SELECT id, name, type FROM users
    DB-->>Repo: 空のList
    Repo-->>App: 空のList<User>
    App-->>Ctrl: 空のUserListResult
    Ctrl-->>C: 200 OK + 空のUserListResponse
```

## 2. ユーザー詳細取得（GET /user/{id}）

### 正常系

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Repo as IUserRepository<br/>(MyBatisUserRepository)
    participant Mapper as UserMapper
    participant DB as users table

    C->>Ctrl: GET /user/{id}
    activate Ctrl
    
    Note over Ctrl: String → UserId変換
    Ctrl->>App: getUser(UserGetCommand)
    activate App
    
    App->>Repo: findById(UserId)
    activate Repo
    
    Repo->>Mapper: selectById(String)
    activate Mapper
    
    Mapper->>DB: SELECT id, name, type FROM users<br/>WHERE id = ?
    activate DB
    DB-->>Mapper: UserRecord
    deactivate DB
    
    Mapper-->>Repo: UserRecord
    deactivate Mapper
    
    Note over Repo: UserRecord → User変換
    Repo-->>App: Optional<User>
    deactivate Repo
    
    Note over App: User存在確認
    Note over App: User → UserData変換
    App-->>Ctrl: UserGetResult
    deactivate App
    
    Note over Ctrl: UserGetResult → UserDetailResponse変換
    Ctrl-->>C: 200 OK + UserDetailResponse
    deactivate Ctrl
```

### ユーザー未存在の場合

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Repo as IUserRepository
    participant DB as users table
    participant EH as GlobalExceptionHandler

    C->>Ctrl: GET /user/{id}
    Ctrl->>App: getUser(UserGetCommand)
    App->>Repo: findById(UserId)
    Repo->>DB: SELECT id, name, type FROM users<br/>WHERE id = ?
    DB-->>Repo: null
    Repo-->>App: Optional.empty()
    
    Note over App: ユーザー未存在を検知
    App->>App: throw UserNotFoundException
    App-->>Ctrl: UserNotFoundException
    Ctrl-->>EH: UserNotFoundException
    
    Note over EH: ProblemDetail生成
    EH-->>C: 404 Not Found + ProblemDetail
```

## 3. ユーザー登録（POST /user）

### 正常系

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Factory as IUserFactory<br/>(UserFactoryImpl)
    participant DS as UserService
    participant Repo as IUserRepository<br/>(MyBatisUserRepository)
    participant Mapper as UserMapper
    participant DB as users table

    C->>Ctrl: POST /user<br/>{userName: "testuser"}
    activate Ctrl
    
    Note over Ctrl: バリデーション実行<br/>（@Valid）
    Note over Ctrl: UserCreateRequest → UserRegisterCommand変換
    
    Ctrl->>App: register(UserRegisterCommand)
    activate App
    Note over App: @Transactional開始
    
    Note over App: String → UserName変換
    
    App->>Factory: create(UserName)
    activate Factory
    Note over Factory: UUID生成
    Note over Factory: Userエンティティ生成
    Factory-->>App: User
    deactivate Factory
    
    App->>DS: exists(UserName)
    activate DS
    
    DS->>Repo: findByName(UserName)
    activate Repo
    
    Repo->>Mapper: selectByName(String)
    activate Mapper
    
    Mapper->>DB: SELECT id, name, type FROM users<br/>WHERE name = ?
    activate DB
    DB-->>Mapper: null
    deactivate DB
    
    Mapper-->>Repo: null
    deactivate Mapper
    
    Repo-->>DS: Optional.empty()
    deactivate Repo
    
    DS-->>App: false
    deactivate DS
    
    App->>Repo: save(User)
    activate Repo
    
    Note over Repo: User → UserRecord変換
    Repo->>Mapper: merge(UserRecord)
    activate Mapper
    
    Mapper->>DB: MERGE INTO users (id, name, type)<br/>VALUES (?, ?, ?)
    activate DB
    DB-->>Mapper: 1 row affected
    deactivate DB
    
    Mapper-->>Repo: void
    deactivate Mapper
    
    Repo-->>App: void
    deactivate Repo
    
    Note over App: @Transactionalコミット
    Note over App: UserId → String変換
    App-->>Ctrl: UserRegisterResult
    deactivate App
    
    Note over Ctrl: UserRegisterResult → UserCreateResponse変換
    Ctrl-->>C: 200 OK + UserCreateResponse<br/>{createdUserId: "..."}
    deactivate Ctrl
```

### バリデーションエラーの場合

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant EH as GlobalExceptionHandler

    C->>Ctrl: POST /user<br/>{userName: "ab"}
    
    Note over Ctrl: バリデーション実行<br/>（@Valid）<br/>userName長さチェック失敗
    Ctrl->>Ctrl: throw MethodArgumentNotValidException
    Ctrl-->>EH: MethodArgumentNotValidException
    
    Note over EH: ProblemDetail生成
    EH-->>C: 400 Bad Request + ProblemDetail
```

### ユーザー重複の場合

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Factory as IUserFactory
    participant DS as UserService
    participant Repo as IUserRepository
    participant DB as users table
    participant EH as GlobalExceptionHandler

    C->>Ctrl: POST /user<br/>{userName: "existing"}
    Ctrl->>App: register(UserRegisterCommand)
    Note over App: @Transactional開始
    
    App->>Factory: create(UserName)
    Factory-->>App: User
    
    App->>DS: exists(UserName)
    DS->>Repo: findByName(UserName)
    Repo->>DB: SELECT id, name, type FROM users<br/>WHERE name = ?
    DB-->>Repo: UserRecord（既存ユーザー）
    Repo-->>DS: Optional<User>
    DS-->>App: true
    
    Note over App: 重複を検知
    App->>App: throw UserAlreadyExistsException
    Note over App: @Transactionalロールバック
    App-->>Ctrl: UserAlreadyExistsException
    Ctrl-->>EH: UserAlreadyExistsException
    
    Note over EH: ProblemDetail生成
    EH-->>C: 409 Conflict + ProblemDetail
```

## 4. ユーザー更新（PUT /user/{id}）

### 正常系

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant DS as UserService
    participant Repo as IUserRepository<br/>(MyBatisUserRepository)
    participant Mapper as UserMapper
    participant DB as users table

    C->>Ctrl: PUT /user/{id}<br/>{userName: "newname"}
    activate Ctrl
    
    Note over Ctrl: バリデーション実行<br/>（@Valid）
    Note over Ctrl: String → UserId変換
    Note over Ctrl: UserUpdateRequest → UserUpdateCommand変換
    
    Ctrl->>App: update(UserUpdateCommand)
    activate App
    Note over App: @Transactional開始
    
    App->>Repo: findById(UserId)
    activate Repo
    
    Repo->>Mapper: selectById(String)
    activate Mapper
    
    Mapper->>DB: SELECT id, name, type FROM users<br/>WHERE id = ?
    activate DB
    DB-->>Mapper: UserRecord
    deactivate DB
    
    Mapper-->>Repo: UserRecord
    deactivate Mapper
    
    Note over Repo: UserRecord → User変換
    Repo-->>App: Optional<User>
    deactivate Repo
    
    Note over App: User存在確認
    Note over App: String → UserName変換
    Note over App: User.changeName(UserName)呼び出し
    
    App->>DS: exists(UserName)
    activate DS
    
    DS->>Repo: findByName(UserName)
    activate Repo
    
    Repo->>Mapper: selectByName(String)
    activate Mapper
    
    Mapper->>DB: SELECT id, name, type FROM users<br/>WHERE name = ?
    activate DB
    DB-->>Mapper: null
    deactivate DB
    
    Mapper-->>Repo: null
    deactivate Mapper
    
    Repo-->>DS: Optional.empty()
    deactivate Repo
    
    DS-->>App: false
    deactivate DS
    
    App->>Repo: save(User)
    activate Repo
    
    Note over Repo: User → UserRecord変換
    Repo->>Mapper: merge(UserRecord)
    activate Mapper
    
    Mapper->>DB: MERGE INTO users (id, name, type)<br/>VALUES (?, ?, ?)
    activate DB
    DB-->>Mapper: 1 row affected
    deactivate DB
    
    Mapper-->>Repo: void
    deactivate Mapper
    
    Repo-->>App: void
    deactivate Repo
    
    Note over App: @Transactionalコミット
    App-->>Ctrl: void
    deactivate App
    
    Ctrl-->>C: 200 OK
    deactivate Ctrl
```

### ユーザー未存在の場合

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Repo as IUserRepository
    participant DB as users table
    participant EH as GlobalExceptionHandler

    C->>Ctrl: PUT /user/{id}<br/>{userName: "newname"}
    Ctrl->>App: update(UserUpdateCommand)
    Note over App: @Transactional開始
    
    App->>Repo: findById(UserId)
    Repo->>DB: SELECT id, name, type FROM users<br/>WHERE id = ?
    DB-->>Repo: null
    Repo-->>App: Optional.empty()
    
    Note over App: ユーザー未存在を検知
    App->>App: throw UserNotFoundException
    Note over App: @Transactionalロールバック
    App-->>Ctrl: UserNotFoundException
    Ctrl-->>EH: UserNotFoundException
    
    Note over EH: ProblemDetail生成
    EH-->>C: 404 Not Found + ProblemDetail
```

### ユーザー名重複の場合

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant DS as UserService
    participant Repo as IUserRepository
    participant DB as users table
    participant EH as GlobalExceptionHandler

    C->>Ctrl: PUT /user/{id}<br/>{userName: "existing"}
    Ctrl->>App: update(UserUpdateCommand)
    Note over App: @Transactional開始
    
    App->>Repo: findById(UserId)
    Repo->>DB: SELECT id, name, type FROM users<br/>WHERE id = ?
    DB-->>Repo: UserRecord
    Repo-->>App: Optional<User>
    
    Note over App: User.changeName(UserName)呼び出し
    
    App->>DS: exists(UserName)
    DS->>Repo: findByName(UserName)
    Repo->>DB: SELECT id, name, type FROM users<br/>WHERE name = ?
    DB-->>Repo: UserRecord（別ユーザー）
    Repo-->>DS: Optional<User>
    DS-->>App: true
    
    Note over App: 重複を検知
    App->>App: throw UserAlreadyExistsException
    Note over App: @Transactionalロールバック
    App-->>Ctrl: UserAlreadyExistsException
    Ctrl-->>EH: UserAlreadyExistsException
    
    Note over EH: ProblemDetail生成
    EH-->>C: 409 Conflict + ProblemDetail
```

## 5. ユーザー削除（DELETE /user/{id}）

### 正常系（ユーザー存在）

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Repo as IUserRepository<br/>(MyBatisUserRepository)
    participant Mapper as UserMapper
    participant DB as users table

    C->>Ctrl: DELETE /user/{id}
    activate Ctrl
    
    Note over Ctrl: String → UserId変換
    Note over Ctrl: UserDeleteCommand生成
    
    Ctrl->>App: delete(UserDeleteCommand)
    activate App
    Note over App: @Transactional開始
    
    App->>Repo: findById(UserId)
    activate Repo
    
    Repo->>Mapper: selectById(String)
    activate Mapper
    
    Mapper->>DB: SELECT id, name, type FROM users<br/>WHERE id = ?
    activate DB
    DB-->>Mapper: UserRecord
    deactivate DB
    
    Mapper-->>Repo: UserRecord
    deactivate Mapper
    
    Repo-->>App: Optional<User>
    deactivate Repo
    
    Note over App: User存在確認
    
    App->>Repo: delete(UserId)
    activate Repo
    
    Repo->>Mapper: deleteById(String)
    activate Mapper
    
    Mapper->>DB: DELETE FROM users<br/>WHERE id = ?
    activate DB
    DB-->>Mapper: 1 row affected
    deactivate DB
    
    Mapper-->>Repo: 1
    deactivate Mapper
    
    Repo-->>App: void
    deactivate Repo
    
    Note over App: @Transactionalコミット
    App-->>Ctrl: void
    deactivate App
    
    Ctrl-->>C: 200 OK
    deactivate Ctrl
```

### ユーザー未存在の場合（冪等性）

```mermaid
sequenceDiagram
    participant C as Client
    participant Ctrl as UserController
    participant App as UserApplicationService
    participant Repo as IUserRepository
    participant DB as users table

    C->>Ctrl: DELETE /user/{id}
    Ctrl->>App: delete(UserDeleteCommand)
    Note over App: @Transactional開始
    
    App->>Repo: findById(UserId)
    Repo->>DB: SELECT id, name, type FROM users<br/>WHERE id = ?
    DB-->>Repo: null
    Repo-->>App: Optional.empty()
    
    Note over App: ユーザー未存在<br/>冪等性のため正常終了
    Note over App: @Transactionalコミット
    App-->>Ctrl: void
    Ctrl-->>C: 200 OK
```

## レイヤー間のデータ変換

### Controller → Application

| Controller | Application |
|------------|-------------|
| String id | UserId（値オブジェクト） |
| UserCreateRequest | UserRegisterCommand |
| UserUpdateRequest | UserUpdateCommand |
| - | UserDeleteCommand |

### Application → Controller

| Application | Controller |
|-------------|------------|
| UserListResult | UserListResponse |
| UserGetResult | UserDetailResponse |
| UserRegisterResult | UserCreateResponse |

### Domain → Application

| Domain | Application |
|--------|-------------|
| User | UserData |
| UserId | String |
| UserName | String |

### Infrastructure → Domain

| Infrastructure | Domain |
|----------------|--------|
| UserRecord | User |
| String | UserId |
| String | UserName |
| Integer | UserType |

## トランザクション境界

以下のメソッドでトランザクションが開始・終了する：

- `UserApplicationService.register()` - ユーザー登録
- `UserApplicationService.update()` - ユーザー更新
- `UserApplicationService.delete()` - ユーザー削除

参照系（`getUserList()`, `getUser()`）は `@Transactional(readOnly = true)` を付与。
