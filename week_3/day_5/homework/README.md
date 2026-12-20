# TypeScript Starter Project (`week_3/day_5/homework`)

A minimal TypeScript starter project configured with **ES Modules**, **strict `tsconfig.json`**, **`tsx`** for direct TypeScript execution, and **`zod`** for runtime schema validation.

---

## Project Structure

```text
week_3/day_5/homework/
├── src/
│   ├── config.ts       # Zod-validated application configuration
│   └── index.ts        # Starter entrypoint
├── package.json        # Dependencies and npm scripts
├── tsconfig.json       # TypeScript compiler configuration
├── .gitignore
└── README.md
```

---

## 1. Install Dependencies

Open a terminal inside `week_3/day_5/homework/`:

```powershell
cd week_3\day_5\homework
npm install
```

### Installing Packages Individually (Reference)

If starting from scratch in a new folder:

```powershell
# Initialize package.json
npm init -y

# Install runtime dependencies (Zod)
npm install zod

# Install TypeScript & dev tooling
npm install -D typescript tsx @types/node

# Generate a starter tsconfig.json (optional)
npx tsc --init
```

---

## 2. Commands to Run the TypeScript Application

### Run Directly (Development — No Build Step)

```powershell
# Using npm script
npm run dev

# Or run any .ts file directly with tsx
npx tsx src/index.ts

# Auto-reload on file changes
npm run watch
```

### Type-Check Only

```powershell
npm run typecheck
```

### Compile to JavaScript and Run (Production)

```powershell
# Compile src/*.ts -> dist/*.js
npm run build

# Run compiled JavaScript
npm start
```
