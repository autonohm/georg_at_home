#include "text_rules.hpp"

#include <gtest/gtest.h>

using mission_runner::extract_name;
using mission_runner::heard_words;

TEST(HeardWords, FindsAllWordsInShortAnswers)
{
  EXPECT_TRUE(heard_words("Yes, go!", "yes go", 4));
  EXPECT_TRUE(heard_words("yes I do", "yes", 0));
  EXPECT_FALSE(heard_words("yesterday", "yes", 0));
  EXPECT_FALSE(heard_words("", "yes", 0));
}

TEST(HeardWords, RejectsLongSentences)
{
  EXPECT_FALSE(heard_words("I will turn after you say yes go", "yes go", 4));
}

TEST(ExtractName, ReadsNamePhrasesAndSingleWords)
{
  EXPECT_EQ(extract_name("my name is anna"), "Anna");
  EXPECT_EQ(extract_name("I'm Bob."), "Bob");
  EXPECT_EQ(extract_name("Clara!"), "Clara");
  EXPECT_EQ(extract_name("I like tea a lot"), "");
  EXPECT_EQ(extract_name(""), "");
}
