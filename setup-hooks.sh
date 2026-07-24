#!/bin/bash

# Setup version-controlled Git hooks for DataLens AI Studio
echo "⚙️ Setting up Git hooks for DataLens repository..."

chmod +x .githooks/pre-commit .githooks/pre-push
git config core.hooksPath .githooks

echo "✅ Success! Git hooks configured (.githooks/ directory enabled)."
echo "🔒 Protected branch rules active: Direct commits and direct/force pushes to 'main' are blocked."
