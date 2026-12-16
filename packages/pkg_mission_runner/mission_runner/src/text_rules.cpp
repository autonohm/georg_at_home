// Small text rules of the dialog blocks; no ROS in here.
#include "text_rules.hpp"

#include <algorithm>
#include <cctype>
#include <regex>
#include <sstream>
#include <vector>

namespace mission_runner
{
namespace
{
std::vector<std::string> letter_words(const std::string & text)
{
  std::vector<std::string> words;
  std::string word;
  for (const char c : text + " ")
  {
    if (std::isalpha(static_cast<unsigned char>(c)))
    {
      word += static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    }
    else if (!word.empty())
    {
      words.push_back(word);
      word.clear();
    }
  }
  return words;
}

std::string capitalised(std::string word)
{
  std::transform(word.begin(), word.end(), word.begin(),
                 [](unsigned char c) { return std::tolower(c); });
  word[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(word[0])));
  return word;
}
}  // namespace

bool heard_words(const std::string & text, const std::string & words, int max_words)
{
  const auto heard = letter_words(text);
  if (max_words > 0 && static_cast<int>(heard.size()) > max_words) return false;
  const auto wanted = letter_words(words);
  return !heard.empty() && std::all_of(wanted.begin(), wanted.end(), [&](const auto & word) {
    return std::find(heard.begin(), heard.end(), word) != heard.end();
  });
}

std::string extract_name(const std::string & text)
{
  static const std::regex pattern(
    R"((?:I am|I'm|my name is|call me)\s+(?:der |die )?(\w[\w\-]*))", std::regex::icase);
  std::smatch match;
  if (std::regex_search(text, match, pattern)) return capitalised(match[1]);
  std::istringstream stream(text);
  std::vector<std::string> words;
  for (std::string word; stream >> word;) words.push_back(word);
  if (words.size() != 1) return "";
  auto word = words[0];
  word.erase(std::remove_if(word.begin(), word.end(),
                            [](unsigned char c) { return std::string(".!?,").find(c) != std::string::npos; }),
             word.end());
  return word.empty() ? "" : capitalised(word);
}
}  // namespace mission_runner
