package com.imranrunner.app.data.db

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.Transaction
import androidx.room.Update
import androidx.room.Upsert
import kotlinx.coroutines.flow.Flow

@Dao
interface ActivityDao {
    @Query("SELECT * FROM activities WHERE status != 'RECORDING' ORDER BY startedAtMs DESC, id DESC")
    fun observeFinished(): Flow<List<ActivityEntity>>

    @Query("SELECT * FROM activities WHERE id = :id")
    suspend fun get(id: Long): ActivityEntity?

    @Query("SELECT uuid FROM activities")
    suspend fun uuids(): List<String>

    @Query("SELECT id FROM activities WHERE status != 'RECORDING' ORDER BY startedAtMs")
    suspend fun finishedIds(): List<Long>

    @Insert
    suspend fun insert(activity: ActivityEntity): Long

    @Update
    suspend fun update(activity: ActivityEntity)

    @Query("UPDATE activities SET status = 'SAVED' WHERE id = :id AND status = 'DRAFT'")
    suspend fun markSaved(id: Long): Int

    @Query("UPDATE activities SET title = :title, notes = :notes, type = :type WHERE id = :id")
    suspend fun edit(id: Long, title: String, notes: String, type: String)

    @Query("UPDATE activities SET averageHeartRate = :average, maxHeartRate = :highest WHERE id = :id")
    suspend fun setHeartRate(id: Long, average: Int, highest: Int)

    @Query("DELETE FROM activities WHERE id = :id")
    suspend fun delete(id: Long)

    @Query("DELETE FROM activities")
    suspend fun deleteAll()

    @Query("SELECT * FROM track_points WHERE activityId = :id ORDER BY seq")
    suspend fun points(id: Long): List<TrackPointEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertPoints(points: List<TrackPointEntity>)

    @Upsert
    suspend fun putSession(session: SessionEntity)

    @Query("SELECT * FROM session WHERE id = 1")
    suspend fun session(): SessionEntity?

    @Query("DELETE FROM session")
    suspend fun clearSession()

    /** The points and the state that belongs to them go in together or not at all. */
    @Transaction
    suspend fun append(points: List<TrackPointEntity>, session: SessionEntity) {
        if (points.isNotEmpty()) insertPoints(points)
        putSession(session)
    }

    @Transaction
    suspend fun begin(activity: ActivityEntity, session: (Long) -> SessionEntity): Long {
        val id = insert(activity)
        putSession(session(id))
        return id
    }

    @Transaction
    suspend fun finish(activity: ActivityEntity) {
        update(activity)
        clearSession()
    }

    @Transaction
    suspend fun restore(activity: ActivityEntity, points: (Long) -> List<TrackPointEntity>): Long {
        val id = insert(activity)
        points(id).chunked(500).forEach { insertPoints(it) }
        return id
    }
}

@Database(entities = [ActivityEntity::class, TrackPointEntity::class, SessionEntity::class], version = 1, exportSchema = true)
abstract class AppDatabase : RoomDatabase() {
    abstract fun activities(): ActivityDao

    companion object {
        fun open(context: Context): AppDatabase = Room.databaseBuilder(context, AppDatabase::class.java, "activities.db").build()
    }
}
