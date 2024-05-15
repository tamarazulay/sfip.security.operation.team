using CsvHelper;
using CsvHelper.Configuration;
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace LogServer
{
    class CsvHandle
    {
        private static string csv_file = "data.csv";
        private readonly object fileLock = new object();

        public CsvHandle()
        {
            if (!File.Exists(csv_file)){ 
                WriteHeaderToCSV();
                }
        }
        public void WriteHeaderToCSV()
        {
            try
            {
                // Create a new instance of CsvConfiguration to configure the CSV writer
                var csvConfig = new CsvConfiguration(CultureInfo.InvariantCulture);

                // Set the configuration to include the header
                csvConfig.HasHeaderRecord = true;

                using (var writer = new StreamWriter(csv_file))
                using (var csv = new CsvWriter(writer, csvConfig))
                {
                    // Write the header to the CSV file
                    csv.WriteHeader<Record>();
                    csv.NextRecord();
                }

                Console.WriteLine("[CsvHandle] Header has been written to CSV file.");
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[CsvHandle] Error writing header to CSV file: {ex.Message}");
            }
        }


        public void WriteRecordToCSV(Record record)
        {
            lock (fileLock)
            {
                try
                {
                    List<Record> existingRecords = ReadRecordsFromCSV(csv_file);

                    bool foundExistingRecord = false;
                    foreach (var existingRecord in existingRecords)
                    {
                        if (existingRecord.FeatureName == record.FeatureName &&
                            existingRecord.FuzzingType == record.FuzzingType &&
                            existingRecord.Instrumentation == record.Instrumentation &&
                            existingRecord.Project == record.Project)
                        {
                            // If a record with the same feature name exists, update its test count
                            existingRecord.TestCount += record.TestCount;
                            foundExistingRecord = true;
                            Console.WriteLine("[CsvHandle] New test count: " + existingRecord.TestCount);
                            break;
                        }
                    }

                    // If no existing record was found, add the new record to the list
                    if (!foundExistingRecord)
                    {
                        existingRecords.Add(record);
                    }

                    // Write the updated records back to the CSV file
                    using (var writer = new StreamWriter(csv_file))
                    using (var csv = new CsvWriter(writer, new CsvConfiguration(CultureInfo.InvariantCulture)))
                    {
                        csv.WriteRecords(existingRecords);
                    }

                    Console.WriteLine("[CsvHandle] Record has been written to CSV file.");
                }
                catch (Exception ex)
                {
                    Console.WriteLine($"[CsvHandle] Error writing record to CSV file: {ex.Message}");
                }
            }
        }

        public List<Record> ReadRecordsFromCSV(string filePath)
        {
            List<Record> records = new List<Record>();

            try
            {
                // Check if the file exists
                if (File.Exists(filePath))
                {
                    using (var reader = new StreamReader(filePath))
                    using (var csv = new CsvReader(reader, new CsvConfiguration(CultureInfo.InvariantCulture)))
                    {
                        records = csv.GetRecords<Record>().ToList();
                    }
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[CsvHandle] Error reading CSV file: {ex.Message}");
            }

            return records;
        }
    }
    public class Record
    {
        public string FeatureName { get; set; }
        public string FuzzingType { get; set; }
        public string Project { get; set; }
        public string Instrumentation { get; set; }
        public int TestCount { get; set; }

        public Record()
        {
            TestCount = 1;
        }
    }
}
