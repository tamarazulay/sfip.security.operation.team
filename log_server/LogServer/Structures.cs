using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;

namespace LogServer
{
    public enum Command : uint
    {
        GET_LOG = 0
    }

    public enum Status : uint
    {
        Success = 0,
        Error = 1
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct CommandDataStruct
    {
        public byte[] Data;

        public CommandDataStruct(byte[] data)
        {
            this.Data = data;
        }

        public byte[] ToByteArray()
        {
            return this.Data;
        }
    }
    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct CommandDataHeader
    {
        public int CommandId;
        public int Status;
        public int DataSize;

        public CommandDataHeader(int commandId, int status, int dataSize)
        {
            this.CommandId = commandId;
            this.Status = status;
            this.DataSize = dataSize;
        }

        public byte[] ToByteArray()
        {
            byte[] commandIdBytes = BitConverter.GetBytes(this.CommandId);
            byte[] statusBytes = BitConverter.GetBytes(this.Status);
            byte[] dataSizeBytes = BitConverter.GetBytes(this.DataSize);
            byte[] result = new byte[commandIdBytes.Length + statusBytes.Length + dataSizeBytes.Length];

            Buffer.BlockCopy(commandIdBytes, 0, result, 0, commandIdBytes.Length);
            Buffer.BlockCopy(statusBytes, 0, result, commandIdBytes.Length, statusBytes.Length);
            Buffer.BlockCopy(dataSizeBytes, 0, result, commandIdBytes.Length + statusBytes.Length, dataSizeBytes.Length);

            return result;
        }
    }
    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct CommandStruct
    {
        public CommandDataHeader Header;
        public CommandDataStruct Data;

        public CommandStruct(CommandDataHeader header, CommandDataStruct data)
        {
            this.Header = header;
            this.Data = data;

        }

        public byte[] ToByteArray()
        {
            byte[] header = Header.ToByteArray();
            byte[] dataBytes = Data.ToByteArray();

            return header.Concat(dataBytes).ToArray();


        }
    }
}
