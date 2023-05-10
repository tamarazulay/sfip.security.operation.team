using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Peach.Core.IO;
using Peach.Core;
using Peach.Core.Dom;
using System.IO;
using System.Reflection;
using Peach.Core.Runtime;
using Peach.Core.Analyzers;
using DataModelTestController;
using FuzzerTemplates;
using EseFuzzer;
using Peach.Core.Xsd;
using System.Threading;
using System.Net;

namespace EseFuzzer
{
    class Program
    {
        static void Main(string[] args)
        {

            ESEFuzzer(args);

        }


        static void ESEFuzzer(string[] args)
        {
            if (File.Exists("log.txt"))
            {
                // If file found, delete it    
                File.Delete("log.txt");
                Console.WriteLine("File deleted.");
            }
            if (args.Length < 2)
            {
                Console.WriteLine("Please add args, (xml path and data modle name and ip) ");
            }
            else
            {
                try
                {
                    var dataModel = args[0];
                    var ip = args[1];
                    ServerHandler server = new ServerHandler(dataModel, ip);
                    while (true)
                    {
                        Thread.Sleep(100);
                        continue;
                    }
                }
                catch (Exception e)
                {
                    using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                    {
                        outputFile.WriteLine("Exception in Main:  " + e.Message);
                    }
                }

            }
           

        }



        #region Utils

        static byte[] GetData(Variant x)
        {
            BitStream y = (BitStream)x;
            Stream streamObj = new System.IO.MemoryStream();
            y.CopyTo(streamObj);
            byte[] bb;
            using (MemoryStream ms = new MemoryStream())
            {
                streamObj.CopyTo(ms);
                bb = ms.ToArray();
            }

            return bb;
        }

        static string HexDump(byte[] bytes, int bytesPerLine = 16)
        {
            if (bytes == null) return "<null>";
            int bytesLength = bytes.Length;

            char[] HexChars = "0123456789ABCDEF".ToCharArray();

            int firstHexColumn =
                  8                   // 8 characters for the address
                + 3;                  // 3 spaces

            int firstCharColumn = firstHexColumn
                + bytesPerLine * 3       // - 2 digit for the hexadecimal value and 1 space
                + (bytesPerLine - 1) / 8 // - 1 extra space every 8 characters from the 9th
                + 2;                  // 2 spaces 

            int lineLength = firstCharColumn
                + bytesPerLine           // - characters to show the ascii value
                + Environment.NewLine.Length; // Carriage return and line feed (should normally be 2)

            char[] line = (new System.String(' ', lineLength - 2) + Environment.NewLine).ToCharArray();
            int expectedLines = (bytesLength + bytesPerLine - 1) / bytesPerLine;
            StringBuilder result = new StringBuilder(expectedLines * lineLength);

            for (int i = 0; i < bytesLength; i += bytesPerLine)
            {
                line[0] = HexChars[(i >> 28) & 0xF];
                line[1] = HexChars[(i >> 24) & 0xF];
                line[2] = HexChars[(i >> 20) & 0xF];
                line[3] = HexChars[(i >> 16) & 0xF];
                line[4] = HexChars[(i >> 12) & 0xF];
                line[5] = HexChars[(i >> 8) & 0xF];
                line[6] = HexChars[(i >> 4) & 0xF];
                line[7] = HexChars[(i >> 0) & 0xF];

                int hexColumn = firstHexColumn;
                int charColumn = firstCharColumn;

                for (int j = 0; j < bytesPerLine; j++)
                {
                    if (j > 0 && (j & 7) == 0) hexColumn++;
                    if (i + j >= bytesLength)
                    {
                        line[hexColumn] = ' ';
                        line[hexColumn + 1] = ' ';
                        line[charColumn] = ' ';
                    }
                    else
                    {
                        byte b = bytes[i + j];
                        line[hexColumn] = HexChars[(b >> 4) & 0xF];
                        line[hexColumn + 1] = HexChars[b & 0xF];
                        line[charColumn] = (b < 32 ? '·' : (char)b);
                    }
                    hexColumn += 3;
                    charColumn++;
                }
                result.Append(line);
            }
            return result.ToString();
        }

        #endregion
    }
}
