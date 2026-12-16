#pragma once

#include <string>

namespace mission_runner
{
/// True if every word of `words` occurs in `text` and `text` has at most `max_words` words
/// (0 = any length). Compares lowercase letters only: "Yes, go!" has the words "yes" "go".
bool heard_words(const std::string & text, const std::string & words, int max_words);

/// The name in an answer like "my name is Anna" or a one-word answer, capitalised; else "".
std::string extract_name(const std::string & text);
}  // namespace mission_runner
