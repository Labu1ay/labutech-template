using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace LabutechTemplate.Utils.Extensions
{
  public static class ArrayExtensions
  {
    public static bool IsNullOrEmpty(this System.Collections.ICollection collection) => collection == null || collection.Count == 0;
        
    public static bool ValidateIndex<T>(this ICollection<T> array, int index) => array.Count > index && index >= 0;

    public static T[] GetColumn<T>(this T[,] matrix, int columnNumber)
    {
      return Enumerable.Range(0, matrix.GetLength(0)).Select(x => matrix[x, columnNumber]).ToArray();
    }

    public static T[] GetRow<T>(this T[,] matrix, int rowNumber)
    {
      return Enumerable.Range(0, matrix.GetLength(1)).Select(x => matrix[rowNumber, x]).ToArray();
    }
        
    public static void Shuffle<T>(this List<T> list)
    {
      for (int i = 0; i < list.Count; i++)
      {
        int randomIndex = Random.Range(i, list.Count);
        Swap(list, i, randomIndex);
      }
    }
    
    public static List<T> Shuffled<T>(this List<T> list)
    {
      var copy = new List<T>(list);
      Shuffle(copy);
      return copy;
    }
    
    private static void Swap<T>(List<T> list, int indexA, int indexB) => 
      (list[indexA], list[indexB]) = (list[indexB], list[indexA]);
  }
}