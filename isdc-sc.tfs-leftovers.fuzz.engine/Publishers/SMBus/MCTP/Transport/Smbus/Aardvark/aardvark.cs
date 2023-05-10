/*=========================================================================
| Aardvark Interface Library
|--------------------------------------------------------------------------
| Copyright (c) 2002-2008 Total Phase, Inc.
| All rights reserved.
| www.totalphase.com
|
| Redistribution and use in source and binary forms, with or without
| modification, are permitted provided that the following conditions
| are met:
|
| - Redistributions of source code must retain the above copyright
|   notice, this list of conditions and the following disclaimer.
|
| - Redistributions in binary form must reproduce the above copyright
|   notice, this list of conditions and the following disclaimer in the
|   documentation and/or other materials provided with the distribution.
|
| - Neither the name of Total Phase, Inc. nor the names of its
|   contributors may be used to endorse or promote products derived from
|   this software without specific prior written permission.
|
| THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
| "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
| LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS
| FOR A PARTICULAR PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL THE
| COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT,
| INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING,
| BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
| LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
| CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
| LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN
| ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
| POSSIBILITY OF SUCH DAMAGE.
|--------------------------------------------------------------------------
| To access Aardvark devices through the API:
|
| 1) Use one of the following shared objects:
|      aardvark.so      --  Linux shared object
|      aardvark.dll     --  Windows dynamic link library
|
| 2) Along with one of the following language modules:
|      aardvark.c/h     --  C/C++ API header file and interface module
|      aardvark_py.py   --  Python API
|      aardvark.bas     --  Visual Basic 6 API
|      aardvark.cs      --  C# .NET source
|      aardvark_net.dll --  Compiled .NET binding
 ========================================================================*/
/*Update by Alex Raitses for Windows x32 and x64 support*/
using System;
using System.Reflection;
using System.Runtime.InteropServices;
/*
[assembly: AssemblyTitleAttribute("Aardvark .NET binding")]
[assembly: AssemblyDescriptionAttribute(".NET binding for Aardvark")]
[assembly: AssemblyCompanyAttribute("Total Phase, Inc.")]
[assembly: AssemblyProductAttribute("Aardvark")]
[assembly: AssemblyCopyrightAttribute("Total Phase, Inc. 2009")]
*/
namespace TotalPhase {

public enum AardvarkStatus : int {
    /* General codes (0 to -99) */
    AA_OK                        =    0,
    AA_UNABLE_TO_LOAD_LIBRARY    =   -1,
    AA_UNABLE_TO_LOAD_DRIVER     =   -2,
    AA_UNABLE_TO_LOAD_FUNCTION   =   -3,
    AA_INCOMPATIBLE_LIBRARY      =   -4,
    AA_INCOMPATIBLE_DEVICE       =   -5,
    AA_COMMUNICATION_ERROR       =   -6,
    AA_UNABLE_TO_OPEN            =   -7,
    AA_UNABLE_TO_CLOSE           =   -8,
    AA_INVALID_HANDLE            =   -9,
    AA_CONFIG_ERROR              =  -10,

    /* I2C codes (-100 to -199) */
    AA_I2C_NOT_AVAILABLE         = -100,
    AA_I2C_NOT_ENABLED           = -101,
    AA_I2C_READ_ERROR            = -102,
    AA_I2C_WRITE_ERROR           = -103,
    AA_I2C_SLAVE_BAD_CONFIG      = -104,
    AA_I2C_SLAVE_READ_ERROR      = -105,
    AA_I2C_SLAVE_TIMEOUT         = -106,
    AA_I2C_DROPPED_EXCESS_BYTES  = -107,
    AA_I2C_BUS_ALREADY_FREE      = -108,

    /* SPI codes (-200 to -299) */
    AA_SPI_NOT_AVAILABLE         = -200,
    AA_SPI_NOT_ENABLED           = -201,
    AA_SPI_WRITE_ERROR           = -202,
    AA_SPI_SLAVE_READ_ERROR      = -203,
    AA_SPI_SLAVE_TIMEOUT         = -204,
    AA_SPI_DROPPED_EXCESS_BYTES  = -205,

    /* GPIO codes (-400 to -499) */
    AA_GPIO_NOT_AVAILABLE        = -400,

    /* I2C bus monitor codes (-500 to -599) */
    AA_I2C_MONITOR_NOT_AVAILABLE = -500,
    AA_I2C_MONITOR_NOT_ENABLED   = -501
}

public enum AardvarkConfig : int {
    AA_CONFIG_GPIO_ONLY = 0x00,
    AA_CONFIG_SPI_GPIO  = 0x01,
    AA_CONFIG_GPIO_I2C  = 0x02,
    AA_CONFIG_SPI_I2C   = 0x03,
    AA_CONFIG_QUERY     = 0x80
}

public enum AardvarkI2cFlags : int {
    AA_I2C_NO_FLAGS          = 0x00,
    AA_I2C_10_BIT_ADDR       = 0x01,
    AA_I2C_COMBINED_FMT      = 0x02,
    AA_I2C_NO_STOP           = 0x04,
    AA_I2C_SIZED_READ        = 0x10,
    AA_I2C_SIZED_READ_EXTRA1 = 0x20
}

public enum AardvarkI2cStatus : int {
    AA_I2C_STATUS_OK            = 0,
    AA_I2C_STATUS_BUS_ERROR     = 1,
    AA_I2C_STATUS_SLA_ACK       = 2,
    AA_I2C_STATUS_SLA_NACK      = 3,
    AA_I2C_STATUS_DATA_NACK     = 4,
    AA_I2C_STATUS_ARB_LOST      = 5,
    AA_I2C_STATUS_BUS_LOCKED    = 6,
    AA_I2C_STATUS_LAST_DATA_ACK = 7
}

public enum AardvarkSpiPolarity : int {
    AA_SPI_POL_RISING_FALLING = 0,
    AA_SPI_POL_FALLING_RISING = 1
}

public enum AardvarkSpiPhase : int {
    AA_SPI_PHASE_SAMPLE_SETUP = 0,
    AA_SPI_PHASE_SETUP_SAMPLE = 1
}

public enum AardvarkSpiBitorder : int {
    AA_SPI_BITORDER_MSB = 0,
    AA_SPI_BITORDER_LSB = 1
}

public enum AardvarkSpiSSPolarity : int {
    AA_SPI_SS_ACTIVE_LOW  = 0,
    AA_SPI_SS_ACTIVE_HIGH = 1
}

public enum AardvarkGpioBits : int {
    AA_GPIO_SCL  = 0x01,
    AA_GPIO_SDA  = 0x02,
    AA_GPIO_MISO = 0x04,
    AA_GPIO_SCK  = 0x08,
    AA_GPIO_MOSI = 0x10,
    AA_GPIO_SS   = 0x20
}


//[CLSCompliantAttribute(true)]
public class AardvarkApi {

/*=========================================================================
| HELPER FUNCTIONS / CLASSES
 ========================================================================*/
static long tp_min(long x, long y) { return x < y ? x : y; }

private class GCContext {
    GCHandle[] handles;
    int index;
    public GCContext () {
        handles = new GCHandle[16];
        index   = 0;
    }
    public void add (GCHandle gch) {
        handles[index] = gch;
        index++;
    }
    public void free () {
        while (index != 0) {
            index--;
            handles[index].Free();
        }
    }
}

/*=========================================================================
| VERSION
 ========================================================================*/
[DllImport("aardvark_64", EntryPoint = "c_version")]
private static extern int c_version_64();
[DllImport("aardvark", EntryPoint = "c_version")]
private static extern int c_version_32();

private static int c_version()
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return c_version_32();
        case SupportedOsType.Windows_64:
            return c_version_64();
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
}



public const int AA_API_VERSION    = 0x0500;   // v5.00
public const int AA_REQ_SW_VERSION = 0x0500;   // v5.00

private static short AA_SW_VERSION;
private static short AA_REQ_API_VERSION;
private static bool  AA_LIBRARY_LOADED;

static AardvarkApi () {
    int h = c_version();
    AA_SW_VERSION      = (short)(c_version() & 0xffff);
    AA_REQ_API_VERSION = (short)((c_version() >> 16) & 0xffff);
    AA_LIBRARY_LOADED  = 
        ((AA_SW_VERSION >= AA_REQ_SW_VERSION) &&
         (AA_API_VERSION >= AA_REQ_API_VERSION));
}

/*=========================================================================
| STATUS CODES
 ========================================================================*/
/*
 * All API functions return an integer which is the result of the
 * transaction, or a status code if negative.  The status codes are
 * defined as follows:
 */
// enum AardvarkStatus  (from declaration above)
//     AA_OK                        =    0
//     AA_UNABLE_TO_LOAD_LIBRARY    =   -1
//     AA_UNABLE_TO_LOAD_DRIVER     =   -2
//     AA_UNABLE_TO_LOAD_FUNCTION   =   -3
//     AA_INCOMPATIBLE_LIBRARY      =   -4
//     AA_INCOMPATIBLE_DEVICE       =   -5
//     AA_COMMUNICATION_ERROR       =   -6
//     AA_UNABLE_TO_OPEN            =   -7
//     AA_UNABLE_TO_CLOSE           =   -8
//     AA_INVALID_HANDLE            =   -9
//     AA_CONFIG_ERROR              =  -10
//     AA_I2C_NOT_AVAILABLE         = -100
//     AA_I2C_NOT_ENABLED           = -101
//     AA_I2C_READ_ERROR            = -102
//     AA_I2C_WRITE_ERROR           = -103
//     AA_I2C_SLAVE_BAD_CONFIG      = -104
//     AA_I2C_SLAVE_READ_ERROR      = -105
//     AA_I2C_SLAVE_TIMEOUT         = -106
//     AA_I2C_DROPPED_EXCESS_BYTES  = -107
//     AA_I2C_BUS_ALREADY_FREE      = -108
//     AA_SPI_NOT_AVAILABLE         = -200
//     AA_SPI_NOT_ENABLED           = -201
//     AA_SPI_WRITE_ERROR           = -202
//     AA_SPI_SLAVE_READ_ERROR      = -203
//     AA_SPI_SLAVE_TIMEOUT         = -204
//     AA_SPI_DROPPED_EXCESS_BYTES  = -205
//     AA_GPIO_NOT_AVAILABLE        = -400
//     AA_I2C_MONITOR_NOT_AVAILABLE = -500
//     AA_I2C_MONITOR_NOT_ENABLED   = -501


/*=========================================================================
| GENERAL TYPE DEFINITIONS
 ========================================================================*/
/* Aardvark handle type definition */
/* typedef Aardvark => int */

/*
 * Deprecated type definitions.
 *
 * These are only for use with legacy code and
 * should not be used for new development.
 */
/* typedef aa_u08 => byte */

/* typedef aa_u16 => short */

/* typedef aa_u32 => int */

/* typedef aa_s08 => byte */

/* typedef aa_s16 => short */

/* typedef aa_s32 => int */

/*
 * Aardvark version matrix.
 *
 * This matrix describes the various version dependencies
 * of Aardvark components.  It can be used to determine
 * which component caused an incompatibility error.
 *
 * All version numbers are of the format:
 *   (major << 8) | minor
 *
 * ex. v1.20 would be encoded as:  0x0114
 */
[StructLayout(LayoutKind.Sequential)]
public struct AardvarkVersion {
    /* Software, firmware, and hardware versions. */
    public short software;
    public short firmware;
    public short hardware;

    /* Firmware requires that software must be >= this version. */
    public short sw_req_by_fw;

    /* Software requires that firmware must be >= this version. */
    public short fw_req_by_sw;

    /* Software requires that the API interface must be >= this version. */
    public short api_req_by_sw;
}


/*=========================================================================
| GENERAL API
 ========================================================================*/
/*
 * Get a list of ports to which Aardvark devices are attached.
 *
 * nelem   = maximum number of elements to return
 * devices = array into which the port numbers are returned
 *
 * Each element of the array is written with the port number.
 * Devices that are in-use are ORed with AA_PORT_NOT_FREE (0x8000).
 *
 * ex.  devices are attached to ports 0, 1, 2
 *      ports 0 and 2 are available, and port 1 is in-use.
 *      array => 0x0000, 0x8001, 0x0002
 *
 * If the array is NULL, it is not filled with any values.
 * If there are more devices than the array size, only the
 * first nmemb port numbers will be written into the array.
 *
 * Returns the number of devices found, regardless of the
 * array size.
 */
public const short AA_PORT_NOT_FREE = unchecked((short)0x8000);
public static int aa_find_devices (
    int      num_devices,
    short[]  devices
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    int devices_num_devices = (int)tp_min(num_devices, devices.Length);
    return net_aa_find_devices(devices_num_devices, devices);
}

/*
 * Get a list of ports to which Aardvark devices are attached.
 *
 * This function is the same as aa_find_devices() except that
 * it returns the unique IDs of each Aardvark device.  The IDs
 * are guaranteed to be non-zero if valid.
 *
 * The IDs are the unsigned integer representation of the 10-digit
 * serial numbers.
 */
public static int aa_find_devices_ext (
    int      num_devices,
    short[]  devices,
    int      num_ids,
    int[]    unique_ids
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    int devices_num_devices = (int)tp_min(num_devices, devices.Length);
    int unique_ids_num_ids = (int)tp_min(num_ids, unique_ids.Length);
    return net_aa_find_devices_ext(devices_num_devices, devices, unique_ids_num_ids, unique_ids);
}

/*
 * Open the Aardvark port.
 *
 * The port number is a zero-indexed integer.
 *
 * The port number is the same as that obtained from the
 * aa_find_devices() function above.
 *
 * Returns an Aardvark handle, which is guaranteed to be
 * greater than zero if it is valid.
 *
 * This function is recommended for use in simple applications
 * where extended information is not required.  For more complex
 * applications, the use of aa_open_ext() is recommended.
 */
public static int aa_open (
    int  port_number
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_open(port_number);
}

/*
 * Open the Aardvark port, returning extended information
 * in the supplied structure.  Behavior is otherwise identical
 * to aa_open() above.  If 0 is passed as the pointer to the
 * structure, this function is exactly equivalent to aa_open().
 *
 * The structure is zeroed before the open is attempted.
 * It is filled with whatever information is available.
 *
 * For example, if the firmware version is not filled, then
 * the device could not be queried for its version number.
 *
 * This function is recommended for use in complex applications
 * where extended information is required.  For more simple
 * applications, the use of aa_open() is recommended.
 */
[StructLayout(LayoutKind.Sequential)]
public struct AardvarkExt {
    /* Version matrix */
    public AardvarkVersion version;

    /* Features of this device. */
    public int             features;
}

public static int aa_open_ext (
    int              port_number,
    ref AardvarkExt  aa_ext
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_open_ext(port_number, ref aa_ext);
}

/* Close the Aardvark port. */
public static int aa_close (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_close(aardvark);
}

/*
 * Return the port for this Aardvark handle.
 *
 * The port number is a zero-indexed integer.
 */
public static int aa_port (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_port(aardvark);
}

/*
 * Return the device features as a bit-mask of values, or
 * an error code if the handle is not valid.
 */
public const int AA_FEATURE_SPI = 0x00000001;
public const int AA_FEATURE_I2C = 0x00000002;
public const int AA_FEATURE_GPIO = 0x00000008;
public const int AA_FEATURE_I2C_MONITOR = 0x00000010;
public static int aa_features (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_features(aardvark);
}

/*
 * Return the unique ID for this Aardvark adapter.
 * IDs are guaranteed to be non-zero if valid.
 * The ID is the unsigned integer representation of the
 * 10-digit serial number.
 */
public static int aa_unique_id (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_unique_id(aardvark);
}

/*
 * Return the status string for the given status code.
 * If the code is not valid or the library function cannot
 * be loaded, return a NULL string.
 */
public static string aa_status_string (
    int  status
)
{
    if (!AA_LIBRARY_LOADED) return null;
    return Marshal.PtrToStringAnsi(net_aa_status_string(status));
}

/*
 * Enable logging to a file.  The handle must be standard file
 * descriptor.  In C, a file descriptor can be obtained by using
 * the ANSI C function "open" or by using the function "fileno"
 * on a FILE* stream.  A FILE* stream can be obtained using "fopen"
 * or can correspond to the common "stdout" or "stderr" --
 * available when including stdlib.h
 */
public static int aa_log (
    int  aardvark,
    int  level,
    int  handle
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_log(aardvark, level, handle);
}

/*
 * Return the version matrix for the device attached to the
 * given handle.  If the handle is 0 or invalid, only the
 * software and required api versions are set.
 */
public static int aa_version (
    int                  aardvark,
    ref AardvarkVersion  version
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_version(aardvark, ref version);
}

/*
 * Configure the device by enabling/disabling I2C, SPI, and
 * GPIO functions.
 */
// enum AardvarkConfig  (from declaration above)
//     AA_CONFIG_GPIO_ONLY = 0x00
//     AA_CONFIG_SPI_GPIO  = 0x01
//     AA_CONFIG_GPIO_I2C  = 0x02
//     AA_CONFIG_SPI_I2C   = 0x03
//     AA_CONFIG_QUERY     = 0x80

public const int AA_CONFIG_SPI_MASK = 0x00000001;
public const int AA_CONFIG_I2C_MASK = 0x00000002;
public static int aa_configure (
    int             aardvark,
    AardvarkConfig  config
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_configure(aardvark, config);
}

/*
 * Configure the target power pins.
 * This is only supported on hardware versions >= 2.00
 */
public const byte AA_TARGET_POWER_NONE = 0x00;
public const byte AA_TARGET_POWER_BOTH = 0x03;
public const byte AA_TARGET_POWER_QUERY = 0x80;
public static int aa_target_power (
    int   aardvark,
    byte  power_mask
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_target_power(aardvark, power_mask);
}

/*
 * Sleep for the specified number of milliseconds
 * Accuracy depends on the operating system scheduler
 * Returns the number of milliseconds slept
 */
public static int aa_sleep_ms (
    int  milliseconds
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_sleep_ms(milliseconds);
}


/*=========================================================================
| ASYNC MESSAGE POLLING
 ========================================================================*/
/*
 * Polling function to check if there are any asynchronous
 * messages pending for processing. The function takes a timeout
 * value in units of milliseconds.  If the timeout is < 0, the
 * function will block until data is received.  If the timeout is 0,
 * the function will perform a non-blocking check.
 */
public const int AA_ASYNC_NO_DATA = 0x00000000;
public const int AA_ASYNC_I2C_READ = 0x00000001;
public const int AA_ASYNC_I2C_WRITE = 0x00000002;
public const int AA_ASYNC_SPI = 0x00000004;
public const int AA_ASYNC_I2C_MONITOR = 0x00000008;
public static int aa_async_poll (
    int  aardvark,
    int  timeout
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_async_poll(aardvark, timeout);
}


/*=========================================================================
| I2C API
 ========================================================================*/
/* Free the I2C bus. */
public static int aa_i2c_free_bus (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_free_bus(aardvark);
}

/*
 * Set the I2C bit rate in kilohertz.  If a zero is passed as the
 * bitrate, the bitrate is unchanged and the current bitrate is
 * returned.
 */
public static int aa_i2c_bitrate (
    int  aardvark,
    int  bitrate_khz
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_bitrate(aardvark, bitrate_khz);
}

/*
 * Set the bus lock timeout.  If a zero is passed as the timeout,
 * the timeout is unchanged and the current timeout is returned.
 */
public static int aa_i2c_bus_timeout (
    int    aardvark,
    short  timeout_ms
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_bus_timeout(aardvark, timeout_ms);
}

// enum AardvarkI2cFlags  (from declaration above)
//     AA_I2C_NO_FLAGS          = 0x00
//     AA_I2C_10_BIT_ADDR       = 0x01
//     AA_I2C_COMBINED_FMT      = 0x02
//     AA_I2C_NO_STOP           = 0x04
//     AA_I2C_SIZED_READ        = 0x10
//     AA_I2C_SIZED_READ_EXTRA1 = 0x20

/* Read a stream of bytes from the I2C slave device. */
public static int aa_i2c_read (
    int               aardvark,
    short             slave_addr,
    AardvarkI2cFlags  flags,
    short             num_bytes,
    byte[]            data_in
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_in_num_bytes = (short)tp_min(num_bytes, data_in.Length);
    return net_aa_i2c_read(aardvark, slave_addr, flags, data_in_num_bytes, data_in);
}

// enum AardvarkI2cStatus  (from declaration above)
//     AA_I2C_STATUS_OK            = 0
//     AA_I2C_STATUS_BUS_ERROR     = 1
//     AA_I2C_STATUS_SLA_ACK       = 2
//     AA_I2C_STATUS_SLA_NACK      = 3
//     AA_I2C_STATUS_DATA_NACK     = 4
//     AA_I2C_STATUS_ARB_LOST      = 5
//     AA_I2C_STATUS_BUS_LOCKED    = 6
//     AA_I2C_STATUS_LAST_DATA_ACK = 7

/*
 * Read a stream of bytes from the I2C slave device.
 * This API function returns the number of bytes read into
 * the num_read variable.  The return value of the function
 * is a status code.
 */
public static int aa_i2c_read_ext (
    int               aardvark,
    short             slave_addr,
    AardvarkI2cFlags  flags,
    short             num_bytes,
    byte[]            data_in,
    ref short         num_read
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_in_num_bytes = (short)tp_min(num_bytes, data_in.Length);
    return net_aa_i2c_read_ext(aardvark, slave_addr, flags, data_in_num_bytes, data_in, ref num_read);
}

/* Write a stream of bytes to the I2C slave device. */
public static int aa_i2c_write (
    int               aardvark,
    short             slave_addr,
    AardvarkI2cFlags  flags,
    short             num_bytes,
    byte[]            data_out
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_out_num_bytes = (short)tp_min(num_bytes, data_out.Length);
    return net_aa_i2c_write(aardvark, slave_addr, flags, data_out_num_bytes, data_out);
}

/*
 * Write a stream of bytes to the I2C slave device.
 * This API function returns the number of bytes written into
 * the num_written variable.  The return value of the function
 * is a status code.
 */
public static int aa_i2c_write_ext (
    int               aardvark,
    short             slave_addr,
    AardvarkI2cFlags  flags,
    short             num_bytes,
    byte[]            data_out,
    ref short         num_written
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_out_num_bytes = (short)tp_min(num_bytes, data_out.Length);
    return net_aa_i2c_write_ext(aardvark, slave_addr, flags, data_out_num_bytes, data_out, ref num_written);
}

/* Enable/Disable the Aardvark as an I2C slave device */
public static int aa_i2c_slave_enable (
    int    aardvark,
    byte   addr,
    short  maxTxBytes,
    short  maxRxBytes
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_slave_enable(aardvark, addr, maxTxBytes, maxRxBytes);
}

public static int aa_i2c_slave_disable (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_slave_disable(aardvark);
}

/*
 * Set the slave response in the event the Aardvark is put
 * into slave mode and contacted by a Master.
 */
public static int aa_i2c_slave_set_response (
    int     aardvark,
    byte    num_bytes,
    byte[]  data_out
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    byte data_out_num_bytes = (byte)tp_min(num_bytes, data_out.Length);
    return net_aa_i2c_slave_set_response(aardvark, data_out_num_bytes, data_out);
}

/*
 * Return number of bytes written from a previous
 * Aardvark->I2C_master transmission.  Since the transmission is
 * happening asynchronously with respect to the PC host
 * software, there could be responses queued up from many
 * previous write transactions.
 */
public static int aa_i2c_slave_write_stats (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_slave_write_stats(aardvark);
}

/* Read the bytes from an I2C slave reception */
public static int aa_i2c_slave_read (
    int       aardvark,
    ref byte  addr,
    short     num_bytes,
    byte[]    data_in
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_in_num_bytes = (short)tp_min(num_bytes, data_in.Length);
    return net_aa_i2c_slave_read(aardvark, ref addr, data_in_num_bytes, data_in);
}

/* Extended functions that return status code */
public static int aa_i2c_slave_write_stats_ext (
    int        aardvark,
    ref short  num_written
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_slave_write_stats_ext(aardvark, ref num_written);
}

public static int aa_i2c_slave_read_ext (
    int        aardvark,
    ref byte   addr,
    short      num_bytes,
    byte[]     data_in,
    ref short  num_read
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_in_num_bytes = (short)tp_min(num_bytes, data_in.Length);
    return net_aa_i2c_slave_read_ext(aardvark, ref addr, data_in_num_bytes, data_in, ref num_read);
}

/*
 * Enable the I2C bus monitor
 * This disables all other functions on the Aardvark adapter
 */
public static int aa_i2c_monitor_enable (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_monitor_enable(aardvark);
}

/* Disable the I2C bus monitor */
public static int aa_i2c_monitor_disable (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_monitor_disable(aardvark);
}

/* Read the data collected by the bus monitor */
public const short AA_I2C_MONITOR_DATA = 0x00ff;
public const short AA_I2C_MONITOR_NACK = 0x0100;
public const short AA_I2C_MONITOR_CMD_START = unchecked((short)0xff00);
public const short AA_I2C_MONITOR_CMD_STOP = unchecked((short)0xff01);
public static int aa_i2c_monitor_read (
    int      aardvark,
    short    num_bytes,
    short[]  data
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_num_bytes = (short)tp_min(num_bytes, data.Length);
    return net_aa_i2c_monitor_read(aardvark, data_num_bytes, data);
}

/*
 * Configure the I2C pullup resistors.
 * This is only supported on hardware versions >= 2.00
 */
public const byte AA_I2C_PULLUP_NONE = 0x00;
public const byte AA_I2C_PULLUP_BOTH = 0x03;
public const byte AA_I2C_PULLUP_QUERY = 0x80;
public static int aa_i2c_pullup (
    int   aardvark,
    byte  pullup_mask
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_i2c_pullup(aardvark, pullup_mask);
}


/*=========================================================================
| SPI API
 ========================================================================*/
/*
 * Set the SPI bit rate in kilohertz.  If a zero is passed as the
 * bitrate, the bitrate is unchanged and the current bitrate is
 * returned.
 */
public static int aa_spi_bitrate (
    int  aardvark,
    int  bitrate_khz
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_spi_bitrate(aardvark, bitrate_khz);
}

/*
 * These configuration parameters specify how to clock the
 * bits that are sent and received on the Aardvark SPI
 * interface.
 *
 *   The polarity option specifies which transition
 *   constitutes the leading edge and which transition is the
 *   falling edge.  For example, AA_SPI_POL_RISING_FALLING
 *   would configure the SPI to idle the SCK clock line low.
 *   The clock would then transition low-to-high on the
 *   leading edge and high-to-low on the trailing edge.
 *
 *   The phase option determines whether to sample or setup on
 *   the leading edge.  For example, AA_SPI_PHASE_SAMPLE_SETUP
 *   would configure the SPI to sample on the leading edge and
 *   setup on the trailing edge.
 *
 *   The bitorder option is used to indicate whether LSB or
 *   MSB is shifted first.
 *
 * See the diagrams in the Aardvark datasheet for
 * more details.
 */
// enum AardvarkSpiPolarity  (from declaration above)
//     AA_SPI_POL_RISING_FALLING = 0
//     AA_SPI_POL_FALLING_RISING = 1

// enum AardvarkSpiPhase  (from declaration above)
//     AA_SPI_PHASE_SAMPLE_SETUP = 0
//     AA_SPI_PHASE_SETUP_SAMPLE = 1

// enum AardvarkSpiBitorder  (from declaration above)
//     AA_SPI_BITORDER_MSB = 0
//     AA_SPI_BITORDER_LSB = 1

/* Configure the SPI master or slave interface */
public static int aa_spi_configure (
    int                  aardvark,
    AardvarkSpiPolarity  polarity,
    AardvarkSpiPhase     phase,
    AardvarkSpiBitorder  bitorder
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_spi_configure(aardvark, polarity, phase, bitorder);
}

/* Write a stream of bytes to the downstream SPI slave device. */
public static int aa_spi_write (
    int     aardvark,
    short   out_num_bytes,
    byte[]  data_out,
    short   in_num_bytes,
    byte[]  data_in
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_out_out_num_bytes = (short)tp_min(out_num_bytes, data_out.Length);
    short data_in_in_num_bytes = (short)tp_min(in_num_bytes, data_in.Length);
    return net_aa_spi_write(aardvark, data_out_out_num_bytes, data_out, data_in_in_num_bytes, data_in);
}

/* Enable/Disable the Aardvark as an SPI slave device */
public static int aa_spi_slave_enable (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_spi_slave_enable(aardvark);
}

public static int aa_spi_slave_disable (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_spi_slave_disable(aardvark);
}

/*
 * Set the slave response in the event the Aardvark is put
 * into slave mode and contacted by a Master.
 */
public static int aa_spi_slave_set_response (
    int     aardvark,
    byte    num_bytes,
    byte[]  data_out
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    byte data_out_num_bytes = (byte)tp_min(num_bytes, data_out.Length);
    return net_aa_spi_slave_set_response(aardvark, data_out_num_bytes, data_out);
}

/* Read the bytes from an SPI slave reception */
public static int aa_spi_slave_read (
    int     aardvark,
    short   num_bytes,
    byte[]  data_in
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    short data_in_num_bytes = (short)tp_min(num_bytes, data_in.Length);
    return net_aa_spi_slave_read(aardvark, data_in_num_bytes, data_in);
}

/*
 * Change the output polarity on the SS line.
 *
 * Note: When configured as an SPI slave, the Aardvark will
 * always be setup with SS as active low.  Hence this function
 * only affects the SPI master functions on the Aardvark.
 */
// enum AardvarkSpiSSPolarity  (from declaration above)
//     AA_SPI_SS_ACTIVE_LOW  = 0
//     AA_SPI_SS_ACTIVE_HIGH = 1

public static int aa_spi_master_ss_polarity (
    int                    aardvark,
    AardvarkSpiSSPolarity  polarity
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_spi_master_ss_polarity(aardvark, polarity);
}


/*=========================================================================
| GPIO API
 ========================================================================*/
/*
 * The following enumerated type maps the named lines on the
 * Aardvark I2C/SPI line to bit positions in the GPIO API.
 * All GPIO API functions will index these lines through an
 * 8-bit masked value.  Thus, each bit position in the mask
 * can be referred back its corresponding line through the
 * enumerated type.
 */
// enum AardvarkGpioBits  (from declaration above)
//     AA_GPIO_SCL  = 0x01
//     AA_GPIO_SDA  = 0x02
//     AA_GPIO_MISO = 0x04
//     AA_GPIO_SCK  = 0x08
//     AA_GPIO_MOSI = 0x10
//     AA_GPIO_SS   = 0x20

/*
 * Configure the GPIO, specifying the direction of each bit.
 *
 * A call to this function will not change the value of the pullup
 * mask in the Aardvark.  This is illustrated by the following
 * example:
 *   (1) Direction mask is first set to 0x00
 *   (2) Pullup is set to 0x01
 *   (3) Direction mask is set to 0x01
 *   (4) Direction mask is later set back to 0x00.
 *
 * The pullup will be active after (4).
 *
 * On Aardvark power-up, the default value of the direction
 * mask is 0x00.
 */
public const byte AA_GPIO_DIR_INPUT = 0;
public const byte AA_GPIO_DIR_OUTPUT = 1;
public static int aa_gpio_direction (
    int   aardvark,
    byte  direction_mask
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_gpio_direction(aardvark, direction_mask);
}

/*
 * Enable an internal pullup on any of the GPIO input lines.
 *
 * Note: If a line is configured as an output, the pullup bit
 * for that line will be ignored, though that pullup bit will
 * be cached in case the line is later configured as an input.
 *
 * By default the pullup mask is 0x00.
 */
public const byte AA_GPIO_PULLUP_OFF = 0;
public const byte AA_GPIO_PULLUP_ON = 1;
public static int aa_gpio_pullup (
    int   aardvark,
    byte  pullup_mask
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_gpio_pullup(aardvark, pullup_mask);
}

/*
 * Read the current digital values on the GPIO input lines.
 *
 * The bits will be ordered as described by AA_GPIO_BITS.  If a
 * line is configured as an output, its corresponding bit
 * position in the mask will be undefined.
 */
public static int aa_gpio_get (
    int  aardvark
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_gpio_get(aardvark);
}

/*
 * Set the outputs on the GPIO lines.
 *
 * Note: If a line is configured as an input, it will not be
 * affected by this call, but the output value for that line
 * will be cached in the event that the line is later
 * configured as an output.
 */
public static int aa_gpio_set (
    int   aardvark,
    byte  value
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_gpio_set(aardvark, value);
}

/*
 * Block until there is a change on the GPIO input lines.
 * Pins configured as outputs will be ignored.
 *
 * The function will return either when a change has occurred or
 * the timeout expires.  The timeout, specified in millisecods, has
 * a precision of ~16 ms. The maximum allowable timeout is
 * approximately 4 seconds. If the timeout expires, this function
 * will return the current state of the GPIO lines.
 *
 * This function will return immediately with the current value
 * of the GPIO lines for the first invocation after any of the
 * following functions are called: aa_configure,
 * aa_gpio_direction, or aa_gpio_pullup.
 *
 * If the function aa_gpio_get is called before calling
 * aa_gpio_change, aa_gpio_change will only register any changes
 * from the value last returned by aa_gpio_get.
 */
public static int aa_gpio_change (
    int    aardvark,
    short  timeout
)
{
    if (!AA_LIBRARY_LOADED) return (int)AardvarkStatus.AA_INCOMPATIBLE_LIBRARY;
    return net_aa_gpio_change(aardvark, timeout);
}

private enum SupportedOsType
{
    Windows_32,
    Windows_64,
    Linux_32,
    Linux_64
}
/// <summary>
/// Get OS type assuming that running environment can be either .NET or MONO
/// </summary>
private static SupportedOsType OsType
{
    get
    {
        if(IntPtr.Size==8)
        {
            return IsLinux ? SupportedOsType.Linux_64 : SupportedOsType.Windows_64;
        }
        return IsLinux ? SupportedOsType.Linux_32 : SupportedOsType.Windows_32;
    }
}

private static bool IsLinux
{
    get
    {
        var os = (int)Environment.OSVersion.Platform;
        return (os == 4) || (os == 6) || (os == 128);
    }
        
}

private static int net_aa_find_devices(
    int num_devices, short[] devices
)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_find_devices_32(num_devices, devices);
        case SupportedOsType.Windows_64:
            return net_aa_find_devices_64(num_devices, devices);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
}

private static int net_aa_find_devices_ext(int num_devices, short[] devices, int num_ids,int[] unique_ids)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_find_devices_ext_32(num_devices, devices, num_ids, unique_ids);
        case SupportedOsType.Windows_64:
            return net_aa_find_devices_ext_64(num_devices, devices, num_ids, unique_ids);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}


private static int net_aa_open(int port_number)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_open_32(port_number);
        case SupportedOsType.Windows_64:
            return net_aa_open_64(port_number);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}
private static int net_aa_open_ext(int port_number, ref AardvarkExt aa_ext)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_open_ext_32(port_number, ref aa_ext);
        case SupportedOsType.Windows_64:
            return net_aa_open_ext_64(port_number, ref aa_ext);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}


private static int net_aa_close(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_close_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_close_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static int net_aa_port(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_port_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_port_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}
private static int net_aa_features(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_features_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_features_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }

}
private static int net_aa_unique_id(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_unique_id_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_unique_id_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }

}

private static IntPtr net_aa_status_string(int status)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_status_string_32(status);
        case SupportedOsType.Windows_64:
            return net_aa_status_string_64(status);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}


private static int net_aa_log(int aardvark, int level, int handle)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_log_32(aardvark, level, handle);
        case SupportedOsType.Windows_64:
            return net_aa_log_64(aardvark, level, handle);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static int net_aa_version(int aardvark, ref AardvarkVersion version)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return  net_aa_version_32(aardvark, ref version);
        case SupportedOsType.Windows_64:
            return net_aa_version_64(aardvark, ref version);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static int net_aa_configure(int aardvark, AardvarkConfig config)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_configure_32(aardvark, config);
        case SupportedOsType.Windows_64:
            return net_aa_configure_64(aardvark, config);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}


private static  int net_aa_target_power(int aardvark, byte power_mask)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_target_power_32(aardvark, power_mask);
        case SupportedOsType.Windows_64:
            return net_aa_target_power_64(aardvark, power_mask);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_sleep_ms(int milliseconds)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_sleep_ms_32(milliseconds);
        case SupportedOsType.Windows_64:
            return net_aa_sleep_ms_64(milliseconds);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_async_poll(int aardvark, int timeout)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_async_poll_32(aardvark, timeout);
        case SupportedOsType.Windows_64:
            return net_aa_async_poll_64(aardvark, timeout);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_i2c_free_bus(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_free_bus_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_free_bus_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_i2c_bitrate(int aardvark, int bitrate_khz)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_bitrate_32(aardvark, bitrate_khz);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_bitrate_64(aardvark, bitrate_khz);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_i2c_bus_timeout(int aardvark, short timeout_ms)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_bus_timeout_32(aardvark, timeout_ms);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_bus_timeout_64(aardvark, timeout_ms);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_i2c_read(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes,  byte[] data_in)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_read_32(aardvark, slave_addr, flags, num_bytes, data_in);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_read_64(aardvark, slave_addr, flags, num_bytes, data_in);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_i2c_read_ext(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes,  byte[] data_in, ref short num_read)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_read_ext_32(aardvark, slave_addr, flags, num_bytes, data_in, ref num_read);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_read_ext_64(aardvark, slave_addr, flags, num_bytes, data_in, ref num_read);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}

private static  int net_aa_i2c_write(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, byte[] data_out)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_write_32(aardvark, slave_addr, flags, num_bytes, data_out);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_write_64(aardvark, slave_addr, flags, num_bytes, data_out);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
    
}
private static int net_aa_i2c_write_ext(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, byte[] data_out, ref short num_written)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_write_ext_32(aardvark, slave_addr, flags, num_bytes, data_out,ref num_written);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_write_ext_64(aardvark, slave_addr, flags, num_bytes, data_out, ref num_written);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_slave_enable(int aardvark, byte addr, short maxTxBytes, short maxRxBytes)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_slave_enable_32(aardvark, addr, maxTxBytes, maxRxBytes);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_slave_enable_64(aardvark, addr, maxTxBytes, maxRxBytes);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_slave_disable(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_slave_disable_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_slave_disable_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_slave_set_response(int aardvark, byte num_bytes,  byte[] data_out)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_slave_set_response_32(aardvark, num_bytes, data_out);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_slave_set_response_64(aardvark, num_bytes, data_out);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_slave_write_stats(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_slave_write_stats_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_slave_write_stats_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_slave_read(int aardvark, ref byte addr, short num_bytes, byte[] data_in)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_slave_read_32(aardvark, ref addr, num_bytes, data_in);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_slave_read_64(aardvark, ref addr, num_bytes, data_in);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_slave_write_stats_ext(int aardvark, ref short num_written)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_slave_write_stats_ext_32(aardvark, ref num_written);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_slave_write_stats_ext_64(aardvark, ref num_written);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_slave_read_ext(int aardvark, ref byte addr, short num_bytes,  byte[] data_in, ref short num_read)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_slave_read_ext_32(aardvark, ref addr, num_bytes, data_in, ref num_read);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_slave_read_ext_64(aardvark, ref addr, num_bytes, data_in, ref num_read);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static int net_aa_i2c_monitor_enable(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_monitor_enable_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_monitor_enable_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_i2c_monitor_disable(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_monitor_disable_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_monitor_disable_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_i2c_monitor_read(int aardvark, short num_bytes,  short[] data)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_monitor_read_32(aardvark, num_bytes, data);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_monitor_read_64(aardvark, num_bytes, data);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_i2c_pullup(int aardvark, byte pullup_mask)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_i2c_pullup_32(aardvark, pullup_mask);
        case SupportedOsType.Windows_64:
            return net_aa_i2c_pullup_64(aardvark, pullup_mask);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_spi_bitrate(int aardvark, int bitrate_khz)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_bitrate_32(aardvark, bitrate_khz);
        case SupportedOsType.Windows_64:
            return net_aa_spi_bitrate_64(aardvark, bitrate_khz);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_spi_configure(int aardvark, AardvarkSpiPolarity polarity, AardvarkSpiPhase phase, AardvarkSpiBitorder bitorder)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_configure_32( aardvark,  polarity,  phase,  bitorder);
        case SupportedOsType.Windows_64:
            return net_aa_spi_configure_64( aardvark,  polarity,  phase,  bitorder);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}


private static  int net_aa_spi_write(int aardvark, short out_num_bytes,  byte[] data_out, short in_num_bytes,  byte[] data_in)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_write_32( aardvark,  out_num_bytes,  data_out,  in_num_bytes,data_in);
        case SupportedOsType.Windows_64:
            return net_aa_spi_write_64( aardvark,  out_num_bytes,  data_out,  in_num_bytes,data_in);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}


private static  int net_aa_spi_slave_enable(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_slave_enable_32( aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_spi_slave_enable_64( aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}


private static  int net_aa_spi_slave_disable(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_slave_disable_32( aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_spi_slave_disable_64( aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_spi_slave_set_response(int aardvark, byte num_bytes,  byte[] data_out)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_slave_set_response_32(aardvark, num_bytes, data_out);
        case SupportedOsType.Windows_64:
            return net_aa_spi_slave_set_response_64(aardvark, num_bytes, data_out);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_spi_slave_read(int aardvark, short num_bytes,  byte[] data_in)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_slave_read_32(aardvark, num_bytes, data_in);
        case SupportedOsType.Windows_64:
            return net_aa_spi_slave_read_64(aardvark, num_bytes, data_in);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_spi_master_ss_polarity(int aardvark, AardvarkSpiSSPolarity polarity)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_spi_master_ss_polarity_32(aardvark, polarity);
        case SupportedOsType.Windows_64:
            return net_aa_spi_master_ss_polarity_64(aardvark, polarity);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}
private static  int net_aa_gpio_direction(int aardvark, byte direction_mask)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_gpio_direction_32(aardvark, direction_mask);
        case SupportedOsType.Windows_64:
            return net_aa_gpio_direction_64(aardvark, direction_mask);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_gpio_pullup(int aardvark, byte pullup_mask)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_gpio_pullup_32(aardvark, pullup_mask);
        case SupportedOsType.Windows_64:
            return net_aa_gpio_pullup_64(aardvark, pullup_mask);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_gpio_get(int aardvark)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_gpio_get_32(aardvark);
        case SupportedOsType.Windows_64:
            return net_aa_gpio_get_64(aardvark);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_gpio_set(int aardvark, byte value)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_gpio_set_32(aardvark,value);
        case SupportedOsType.Windows_64:
            return net_aa_gpio_set_64(aardvark,value);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }    
}

private static  int net_aa_gpio_change(int aardvark, short timeout)
{
    switch (OsType)
    {
        case SupportedOsType.Windows_32:
            return net_aa_gpio_change_32(aardvark, timeout);
        case SupportedOsType.Windows_64:
            return net_aa_gpio_change_64(aardvark, timeout);
        case SupportedOsType.Linux_32:
            throw new NotImplementedException();
        case SupportedOsType.Linux_64:
            throw new NotImplementedException();
        default:
            throw new ArgumentOutOfRangeException();
    }
}
/*=========================================================================
| NATIVE DLL BINDINGS
 ========================================================================*/
#region Win32 Exports
[DllImport("aardvark", EntryPoint = "net_aa_find_devices")]
private static extern int net_aa_find_devices_32(int num_devices, [Out] short[] devices);

[DllImport("aardvark", EntryPoint = "net_aa_find_devices_ext")]
private static extern int net_aa_find_devices_ext_32(int num_devices, [Out] short[] devices, int num_ids, [Out] int[] unique_ids);

[DllImport("aardvark", EntryPoint = "net_aa_open")]
private static extern int net_aa_open_32(int port_number);

[DllImport("aardvark", EntryPoint = "net_aa_open_ext")]
private static extern int net_aa_open_ext_32(int port_number, ref AardvarkExt aa_ext);

[DllImport("aardvark", EntryPoint = "net_aa_close")]
private static extern int net_aa_close_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_port")]
private static extern int net_aa_port_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_features")]
private static extern int net_aa_features_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_unique_id")]
private static extern int net_aa_unique_id_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_status_string")]
private static extern IntPtr net_aa_status_string_32(int status);

[DllImport("aardvark", EntryPoint = "net_aa_log")]
private static extern int net_aa_log_32(int aardvark, int level, int handle);

[DllImport("aardvark", EntryPoint = "net_aa_version")]
private static extern int net_aa_version_32(int aardvark, ref AardvarkVersion version);

[DllImport("aardvark", EntryPoint = "net_aa_configure")]
private static extern int net_aa_configure_32(int aardvark, AardvarkConfig config);

[DllImport("aardvark", EntryPoint = "net_aa_target_power")]
private static extern int net_aa_target_power_32(int aardvark, byte power_mask);

[DllImport("aardvark", EntryPoint = "net_aa_sleep_ms")]
private static extern int net_aa_sleep_ms_32(int milliseconds);

[DllImport("aardvark", EntryPoint = "net_aa_async_poll")]
private static extern int net_aa_async_poll_32(int aardvark, int timeout);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_free_bus")]
private static extern int net_aa_i2c_free_bus_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_bitrate")]
private static extern int net_aa_i2c_bitrate_32(int aardvark, int bitrate_khz);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_bus_timeout")]
private static extern int net_aa_i2c_bus_timeout_32(int aardvark, short timeout_ms);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_read")]
private static extern int net_aa_i2c_read_32(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [Out] byte[] data_in);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_read_ext")]
private static extern int net_aa_i2c_read_ext_32(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [Out] byte[] data_in, ref short num_read);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_write")]
private static extern int net_aa_i2c_write_32(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [In] byte[] data_out);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_write_ext")]
private static extern int net_aa_i2c_write_ext_32(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [In] byte[] data_out, ref short num_written);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_slave_enable")]
private static extern int net_aa_i2c_slave_enable_32(int aardvark, byte addr, short maxTxBytes, short maxRxBytes);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_slave_disable")]
private static extern int net_aa_i2c_slave_disable_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_slave_set_response")]
private static extern int net_aa_i2c_slave_set_response_32(int aardvark, byte num_bytes, [In] byte[] data_out);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_slave_write_stats")]
private static extern int net_aa_i2c_slave_write_stats_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_slave_read")]
private static extern int net_aa_i2c_slave_read_32(int aardvark, ref byte addr, short num_bytes, [Out] byte[] data_in);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_slave_write_stats_ext")]
private static extern int net_aa_i2c_slave_write_stats_ext_32(int aardvark, ref short num_written);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_slave_read_ext")]
private static extern int net_aa_i2c_slave_read_ext_32(int aardvark, ref byte addr, short num_bytes, [Out] byte[] data_in, ref short num_read);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_monitor_enable")]
private static extern int net_aa_i2c_monitor_enable_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_monitor_disable")]
private static extern int net_aa_i2c_monitor_disable_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_monitor_read")]
private static extern int net_aa_i2c_monitor_read_32(int aardvark, short num_bytes, [Out] short[] data);

[DllImport("aardvark", EntryPoint = "net_aa_i2c_pullup")]
private static extern int net_aa_i2c_pullup_32(int aardvark, byte pullup_mask);

[DllImport("aardvark", EntryPoint = "net_aa_spi_bitrate")]
private static extern int net_aa_spi_bitrate_32(int aardvark, int bitrate_khz);

[DllImport("aardvark", EntryPoint = "net_aa_spi_configure")]
private static extern int net_aa_spi_configure_32(int aardvark, AardvarkSpiPolarity polarity, AardvarkSpiPhase phase, AardvarkSpiBitorder bitorder);

[DllImport("aardvark", EntryPoint = "net_aa_spi_write")]
private static extern int net_aa_spi_write_32(int aardvark, short out_num_bytes, [In] byte[] data_out, short in_num_bytes, [Out] byte[] data_in);

[DllImport("aardvark", EntryPoint = "net_aa_spi_slave_enable")]
private static extern int net_aa_spi_slave_enable_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_spi_slave_disable")]
private static extern int net_aa_spi_slave_disable_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_spi_slave_set_response")]
private static extern int net_aa_spi_slave_set_response_32(int aardvark, byte num_bytes, [In] byte[] data_out);

[DllImport("aardvark", EntryPoint = "net_aa_spi_slave_read")]
private static extern int net_aa_spi_slave_read_32(int aardvark, short num_bytes, [Out] byte[] data_in);

[DllImport("aardvark", EntryPoint = "net_aa_spi_master_ss_polarity")]
private static extern int net_aa_spi_master_ss_polarity_32(int aardvark, AardvarkSpiSSPolarity polarity);

[DllImport("aardvark", EntryPoint = "net_aa_gpio_direction")]
private static extern int net_aa_gpio_direction_32(int aardvark, byte direction_mask);

[DllImport("aardvark", EntryPoint = "net_aa_gpio_pullup")]
private static extern int net_aa_gpio_pullup_32(int aardvark, byte pullup_mask);

[DllImport("aardvark", EntryPoint = "net_aa_gpio_get")]
private static extern int net_aa_gpio_get_32(int aardvark);

[DllImport("aardvark", EntryPoint = "net_aa_gpio_set")]
private static extern int net_aa_gpio_set_32(int aardvark, byte value);

[DllImport("aardvark", EntryPoint = "net_aa_gpio_change")]
private static extern int net_aa_gpio_change_32(int aardvark, short timeout);

#endregion


#region Win 64 exports
[DllImport("aardvark_64", EntryPoint = "net_aa_find_devices")]
private static extern int net_aa_find_devices_64(int num_devices, [Out] short[] devices);

[DllImport("aardvark_64", EntryPoint = "net_aa_find_devices_ext")]
private static extern int net_aa_find_devices_ext_64(int num_devices, [Out] short[] devices, int num_ids, [Out] int[] unique_ids);

[DllImport("aardvark_64", EntryPoint = "net_aa_open")]
private static extern int net_aa_open_64(int port_number);

[DllImport("aardvark_64", EntryPoint = "net_aa_open_ext")]
private static extern int net_aa_open_ext_64(int port_number, ref AardvarkExt aa_ext);

[DllImport("aardvark_64", EntryPoint = "net_aa_close")]
private static extern int net_aa_close_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_port")]
private static extern int net_aa_port_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_features")]
private static extern int net_aa_features_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_unique_id")]
private static extern int net_aa_unique_id_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_status_string")]
private static extern IntPtr net_aa_status_string_64(int status);

[DllImport("aardvark_64", EntryPoint = "net_aa_log")]
private static extern int net_aa_log_64(int aardvark, int level, int handle);

[DllImport("aardvark_64", EntryPoint = "net_aa_version")]
private static extern int net_aa_version_64(int aardvark, ref AardvarkVersion version);

[DllImport("aardvark_64", EntryPoint = "net_aa_configure")]
private static extern int net_aa_configure_64(int aardvark, AardvarkConfig config);

[DllImport("aardvark_64", EntryPoint = "net_aa_target_power")]
private static extern int net_aa_target_power_64(int aardvark, byte power_mask);

[DllImport("aardvark_64", EntryPoint = "net_aa_sleep_ms")]
private static extern int net_aa_sleep_ms_64(int milliseconds);

[DllImport("aardvark_64", EntryPoint = "net_aa_async_poll")]
private static extern int net_aa_async_poll_64(int aardvark, int timeout);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_free_bus")]
private static extern int net_aa_i2c_free_bus_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_bitrate")]
private static extern int net_aa_i2c_bitrate_64(int aardvark, int bitrate_khz);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_bus_timeout")]
private static extern int net_aa_i2c_bus_timeout_64(int aardvark, short timeout_ms);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_read")]
private static extern int net_aa_i2c_read_64(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [Out] byte[] data_in);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_read_ext")]
private static extern int net_aa_i2c_read_ext_64(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [Out] byte[] data_in, ref short num_read);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_write")]
private static extern int net_aa_i2c_write_64(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [In] byte[] data_out);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_write_ext")]
private static extern int net_aa_i2c_write_ext_64(int aardvark, short slave_addr, AardvarkI2cFlags flags, short num_bytes, [In] byte[] data_out, ref short num_written);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_slave_enable")]
private static extern int net_aa_i2c_slave_enable_64(int aardvark, byte addr, short maxTxBytes, short maxRxBytes);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_slave_disable")]
private static extern int net_aa_i2c_slave_disable_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_slave_set_response")]
private static extern int net_aa_i2c_slave_set_response_64(int aardvark, byte num_bytes, [In] byte[] data_out);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_slave_write_stats")]
private static extern int net_aa_i2c_slave_write_stats_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_slave_read")]
private static extern int net_aa_i2c_slave_read_64(int aardvark, ref byte addr, short num_bytes, [Out] byte[] data_in);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_slave_write_stats_ext")]
private static extern int net_aa_i2c_slave_write_stats_ext_64(int aardvark, ref short num_written);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_slave_read_ext")]
private static extern int net_aa_i2c_slave_read_ext_64(int aardvark, ref byte addr, short num_bytes, [Out] byte[] data_in, ref short num_read);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_monitor_enable")]
private static extern int net_aa_i2c_monitor_enable_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_monitor_disable")]
private static extern int net_aa_i2c_monitor_disable_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_monitor_read")]
private static extern int net_aa_i2c_monitor_read_64(int aardvark, short num_bytes, [Out] short[] data);

[DllImport("aardvark_64", EntryPoint = "net_aa_i2c_pullup")]
private static extern int net_aa_i2c_pullup_64(int aardvark, byte pullup_mask);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_bitrate")]
private static extern int net_aa_spi_bitrate_64(int aardvark, int bitrate_khz);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_configure")]
private static extern int net_aa_spi_configure_64(int aardvark, AardvarkSpiPolarity polarity, AardvarkSpiPhase phase, AardvarkSpiBitorder bitorder);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_write")]
private static extern int net_aa_spi_write_64(int aardvark, short out_num_bytes, [In] byte[] data_out, short in_num_bytes, [Out] byte[] data_in);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_slave_enable")]
private static extern int net_aa_spi_slave_enable_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_slave_disable")]
private static extern int net_aa_spi_slave_disable_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_slave_set_response")]
private static extern int net_aa_spi_slave_set_response_64(int aardvark, byte num_bytes, [In] byte[] data_out);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_slave_read")]
private static extern int net_aa_spi_slave_read_64(int aardvark, short num_bytes, [Out] byte[] data_in);

[DllImport("aardvark_64", EntryPoint = "net_aa_spi_master_ss_polarity")]
private static extern int net_aa_spi_master_ss_polarity_64(int aardvark, AardvarkSpiSSPolarity polarity);

[DllImport("aardvark_64", EntryPoint = "net_aa_gpio_direction")]
private static extern int net_aa_gpio_direction_64(int aardvark, byte direction_mask);

[DllImport("aardvark_64", EntryPoint = "net_aa_gpio_pullup")]
private static extern int net_aa_gpio_pullup_64(int aardvark, byte pullup_mask);

[DllImport("aardvark_64", EntryPoint = "net_aa_gpio_get")]
private static extern int net_aa_gpio_get_64(int aardvark);

[DllImport("aardvark_64", EntryPoint = "net_aa_gpio_set")]
private static extern int net_aa_gpio_set_64(int aardvark, byte value);

[DllImport("aardvark_64", EntryPoint = "net_aa_gpio_change")]
private static extern int net_aa_gpio_change_64(int aardvark, short timeout);

    #endregion


} // class AardvarkApi

} // namespace TotalPhase
