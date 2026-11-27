-- phpMyAdmin SQL Dump
-- version 6.0.0-dev+20261026.c7bb2a19e5
-- https://www.phpmyadmin.net/
--
-- Host: localhost:3306
-- Generation Time: Nov 24, 2026 at 04:26 AM
-- Server version: 8.4.3
-- PHP Version: 8.3.36

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `stok_kebab`
--

-- --------------------------------------------------------

--
-- Table structure for table `admin`
--
CREATE TABLE `admin` (
  `id_admin` int NOT NULL,
  `username` varchar(50) NOT NULL,
  `password` varchar(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `admin`
--

INSERT INTO `admin` (`id_admin`, `username`, `password`) VALUES
(1, 'admin', '123');

-- --------------------------------------------------------

--
-- Table structure for table `barang`
--
CREATE TABLE `barang` (
  `id_barang` int NOT NULL,
  `nama_barang` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `satuan_barang` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `stok` decimal(10,2) NOT NULL DEFAULT '0.00',
  `stok_minimum` decimal(10,2) NOT NULL DEFAULT '0.00'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `barang`
--

INSERT INTO `barang` (`id_barang`, `nama_barang`, `satuan_barang`, `stok`, `stok_minimum`) VALUES
(1, 'Mentega', 'gram', 800.00, 200.00),
(2, 'Daging sapi', 'gram', 2000.00, 500.00),
(3, 'Selada (lettuce)', 'gram', 5000.00, 1000.00),
(4, 'Saus tomat', 'gram', 500.00, 150.00),
(5, 'Saus sambal', 'gram', 1500.00, 300.00),
(6, 'Mayonaise', 'gram', 1500.00, 300.00),
(7, 'Tortilla', 'pack', 3.00, 1.00),
(8, 'Keju', 'lembar', 24.00, 6.00),
(9, 'Sosis', 'pcs', 20.00, 5.00),
(10, 'Telur', 'gram', 1000.00, 250.00),
(11, 'Roti burger', 'porsi', 6.00, 2.00),
(13, 'Plastik HDPE 20 cm', 'gram', 1000.00, 200.00),
(14, 'Plastik HDPE 30 cm', 'gram', 1000.00, 200.00),
(15, 'Tisu kotak kecil', 'pcs', 1.00, 1.00),
(18, 'Beef sapi', 'pcs', 12.00, 6.00),
(19, 'Cabai', '100 gram', 45.00, 1.00);

-- --------------------------------------------------------

--
-- Table structure for table `pemasukan`
--
CREATE TABLE `pemasukan` (
  `id_pemasukan` int NOT NULL,
  `id_barang` int NOT NULL,
  `tanggal_pemasukan` date NOT NULL,
  `jumlah_pemasukan` decimal(10,2) NOT NULL,
  `harga_satuan` decimal(12,2) NOT NULL,
  `harga_total` decimal(12,2) NOT NULL,
  `tgl_expired` date DEFAULT NULL,
  `keterangan` varchar(255) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `pemasukan`
--

INSERT INTO `pemasukan` (`id_pemasukan`, `id_barang`, `tanggal_pemasukan`, `jumlah_pemasukan`, `harga_satuan`, `harga_total`, `tgl_expired`, `keterangan`) VALUES
(5, 18, '2026-11-24', 2.00, 20.00, 40.00, '2027-11-28', NULL),
(6, 18, '2026-11-24', 1.00, 20000.00, 20000.00, '2026-11-30', NULL),
(7, 18, '2026-11-24', 1.00, 10000.00, 10000.00, '2026-11-28', NULL),
(8, 18, '2026-11-24', 1.00, 20000.00, 20000.00, '2027-02-10', NULL);

-- --------------------------------------------------------

--
-- Table structure for table `transaksi`
--
CREATE TABLE `transaksi` (
  `id_transaksi` int NOT NULL,
  `id_barang` int NOT NULL,
  `jenis` enum('keluar','buang') NOT NULL,
  `jumlah_transaksi` decimal(10,2) NOT NULL,
  `alasan` varchar(255) DEFAULT NULL,
  `tanggal_transaksi` date NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `transaksi`
--

INSERT INTO `transaksi` (`id_transaksi`, `id_barang`, `jenis`, `jumlah_transaksi`, `alasan`, `tanggal_transaksi`) VALUES
(2, 19, 'keluar', 5.00, NULL, '2026-11-24'),
(3, 18, 'buang', 1.00, 'Basi', '2026-11-24');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `admin`
--
ALTER TABLE `admin`
  ADD PRIMARY KEY (`id_admin`),
  ADD UNIQUE KEY `username` (`username`);

--
-- Indexes for table `barang`
--
ALTER TABLE `barang`
  ADD PRIMARY KEY (`id_barang`);

--
-- Indexes for table `pemasukan`
--
ALTER TABLE `pemasukan`
  ADD PRIMARY KEY (`id_pemasukan`),
  ADD KEY `fk_pemasukan_barang` (`id_barang`);

--
-- Indexes for table `transaksi`
--
ALTER TABLE `transaksi`
  ADD PRIMARY KEY (`id_transaksi`),
  ADD KEY `fk_transaksi_barang` (`id_barang`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `admin`
--
ALTER TABLE `admin`
  MODIFY `id_admin` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `barang`
--
ALTER TABLE `barang`
  MODIFY `id_barang` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=20;

--
-- AUTO_INCREMENT for table `pemasukan`
--
ALTER TABLE `pemasukan`
  MODIFY `id_pemasukan` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=9;

--
-- AUTO_INCREMENT for table `transaksi`
--
ALTER TABLE `transaksi`
  MODIFY `id_transaksi` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `pemasukan`
--
ALTER TABLE `pemasukan`
  ADD CONSTRAINT `fk_pemasukan_barang` FOREIGN KEY (`id_barang`) REFERENCES `barang` (`id_barang`) ON DELETE RESTRICT ON UPDATE CASCADE;

--
-- Constraints for table `transaksi`
--
ALTER TABLE `transaksi`
  ADD CONSTRAINT `fk_transaksi_barang` FOREIGN KEY (`id_barang`) REFERENCES `barang` (`id_barang`) ON DELETE RESTRICT ON UPDATE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
