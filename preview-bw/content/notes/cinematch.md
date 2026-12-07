---
title: How CineMatch works
kind: project
project: cinematch
status: draft
date: 2026-12-06
summary: Four mrjob MapReduce jobs that score movies by genre similarity and by what similar viewers watched, then multiply the two scores into a hybrid.
tags: Hadoop, MapReduce, mrjob, TF-IDF, Python
---

## The problem

"Because you watched X" is the recommendation everyone knows. There are two classic ways to produce it. Content-based filtering recommends movies that look like the ones you rated (here, by genre). Collaborative filtering recommends movies that people with the same history also rated. Each fails in its own way, and a hybrid tries to cover both. CineMatch builds all three as Hadoop MapReduce jobs so they can be compared on the same data.

The data is the public MovieLens ratings set: 100,004 ratings from 671 users across 9,125 movies.

## The four jobs

All four are Python, written with mrjob, and run on Hadoop (HDFS and YARN) or locally with `-r local`.

1. **Content-based (2 MapReduce steps).** Each movie becomes a genre vector. Rare genres get more weight through IDF, `log(total movies / movies in the genre)`, so "Film-Noir" says more about taste than "Drama". Each user gets a genre profile from the movies they rated, and movies are scored against that profile.
2. **Co-occurrence (2 steps).** Counts how often two movies are rated by the same user. This is the expensive one: the number of pairs grows with the square of each user's history.
3. **Collaborative scoring (2 steps).** For each user and each candidate movie, adds up the user's rating of every movie they've seen times how often that movie co-occurs with the candidate.
4. **Hybrid (1 job).** Multiplies the content score by the collaborative score for each user and movie pair.

Every job writes tab-separated lines, `userId, movieId, title, score`, sorted by user and then by score.

## Why multiply

Multiplying means a movie only ranks high when both methods agree. It also means a movie gets no hybrid score at all unless both methods recommended it to that user, which is the main limit of this design (below).

## The demo

The public demo doesn't run Hadoop. A script turns the job outputs into JSON, and a static page on GitHub Pages reads it, so you can pick a user and compare the three lists without a cluster. It is a precomputed result, and the site labels it as static.

## Where it breaks

- Hybrid results only exist where both methods overlap, so some users get short hybrid lists. The demo should make that obvious or fill the gap.
- Genres are a thin signal. Two dramas can have nothing in common.
- Co-occurrence counts favour popular movies; there's no normalisation for popularity yet.
- New users and new movies get nothing from collaborative filtering until they have ratings (the cold-start problem).

## How I'd build it today

The same logic is a few hundred lines of PySpark or a handful of SQL queries in a warehouse, and embeddings would replace genre vectors. MapReduce is still a clear way to see the shape of the problem: what gets grouped by what, and where the shuffle gets expensive.
