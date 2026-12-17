using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace UnityTraining2026.AI.Editor
{
    public class AiPathMoveWatcher : AssetPostprocessor
    {
        private const string WatchedRoot = "Assets/!AI/";
        private const string RootInstructionsFile = "CLAUDE.md";
        private const string ClaudeConfigDir = ".claude";
        private const string LogPrefix = "[AiPathMoveWatcher]";

        private static readonly string[] ReferenceFilePatterns = { "*.md", "*.yaml" };

        private static void OnPostprocessAllAssets(
            string[] importedAssets, string[] deletedAssets,
            string[] movedAssets, string[] movedFromAssetPaths)
        {
            var moves = CollectWatchedMoves(movedAssets, movedFromAssetPaths);
            if (moves.Count == 0)
            {
                return;
            }

            var projectRoot = Path.GetDirectoryName(Application.dataPath);
            var changedFiles = 0;
            var totalReplacements = 0;

            foreach (var filePath in CollectReferenceFiles(projectRoot))
            {
                var replacements = UpdateReferences(filePath, moves);
                if (replacements > 0)
                {
                    changedFiles++;
                    totalReplacements += replacements;
                }
            }

            if (totalReplacements > 0)
            {
                Debug.Log($"{LogPrefix} Updated {totalReplacements} reference(s) in {changedFiles} file(s) after moving {moves.Count} asset(s) under {WatchedRoot}");
            }
        }

        private static List<(string from, string to)> CollectWatchedMoves(string[] movedAssets, string[] movedFromAssetPaths)
        {
            var moves = new List<(string from, string to)>();
            for (var i = 0; i < movedAssets.Length; i++)
            {
                if (movedFromAssetPaths[i].StartsWith(WatchedRoot))
                {
                    moves.Add((movedFromAssetPaths[i], movedAssets[i]));
                }
            }
            return moves;
        }

        private static IEnumerable<string> CollectReferenceFiles(string projectRoot)
        {
            var rootInstructions = Path.Combine(projectRoot, RootInstructionsFile);
            if (File.Exists(rootInstructions))
            {
                yield return rootInstructions;
            }

            foreach (var directory in new[] { Path.Combine(projectRoot, ClaudeConfigDir), Path.Combine(projectRoot, WatchedRoot.TrimEnd('/')) })
            {
                if (!Directory.Exists(directory))
                {
                    continue;
                }
                foreach (var pattern in ReferenceFilePatterns)
                {
                    foreach (var file in Directory.EnumerateFiles(directory, pattern, SearchOption.AllDirectories))
                    {
                        yield return file;
                    }
                }
            }
        }

        private static int UpdateReferences(string filePath, List<(string from, string to)> moves)
        {
            var text = File.ReadAllText(filePath);
            var updated = text;
            var replacements = 0;

            foreach (var (from, to) in moves)
            {
                // (?!\w) keeps a moved path from matching inside a longer sibling
                // name (e.g. "Docs" must not rewrite "DocsExtra").
                var pattern = Regex.Escape(from) + @"(?!\w)";
                replacements += Regex.Matches(updated, pattern).Count;
                updated = Regex.Replace(updated, pattern, to.Replace("$", "$$"));
            }

            if (updated != text)
            {
                File.WriteAllText(filePath, updated);
            }
            return replacements;
        }
    }
}
