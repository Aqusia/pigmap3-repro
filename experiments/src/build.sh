#!/bin/sh
# Build experiments/src/restructure -> build/bin/restructure, with the libraries of the main build (run that first).
set -e
cd "$(dirname "$0")/../.."
M=lib/mockturtle
I="-I$M/lib/abcsat -I$M/lib/abcesop -isystem $M/include"
for l in kitty lorina rang parallel_hashmap percy bill; do I="$I -isystem $M/lib/$l"; done
${CXX:-c++} -std=c++17 -O2 -DNDEBUG -DABC_NAMESPACE=pabc -DABC_NO_USE_READLINE -DDISABLE_NAUTY -DFMT_HEADER_ONLY -DLIN64 -fpermissive -w \
  $I -isystem lib/alice/lib/fmt -isystem lib/alice/lib/json experiments/src/restructure.cpp \
  build/lib/mockturtle/lib/abcsat/liblibabcsat.a build/lib/mockturtle/lib/abcesop/liblibabcesop.a -lpthread -o build/bin/restructure
